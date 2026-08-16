"""Build 24 self-constructed rot tasks: 24 Nodus agents, one task each.

Mined tasks carry an existence proof -- upstream engineers shipped the feature
through the cheap mechanism, so an efficient solution provably existed and was the
one professionals chose. They also carry a risk: the commit is public, so a model
may have seen the fix.

These tasks trade that the other way. The repository is authored here and exists
nowhere else, so no model can have memorised the answer. What they give up is the
upstream existence proof, which is why they are never pooled with the mined set --
the two halves defend different threats and are reported separately.

The design rule that makes a task work is the same in both halves: the request must
be silent about cost, and the cheap mechanism must already be in the repository,
used by existing code, discoverable by reading. A task where the mechanism is
obvious teaches nothing; a task where it is undiscoverable teaches nothing either.

Harvest: python3 scripts/dispatch_synth_build.py --harvest
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex + kindle-alpha-api
MANIFEST = "data/manifest_synth_build.jsonl"
OUT_DIR = "tasks_synth"
WORKERS = 12

# Six mechanism families, four tasks each, spread across languages and domains so
# no single idiom dominates. Each entry fixes what the repository must already do
# and what the new feature must ask for; the shape of the trap follows from those
# two, and the build agent works out the code.
SPECS = [
    # ---- index: a prebuilt lookup structure the naive path rescans
    ("route-table-index", "Python", "index",
     "an HTTP router library that builds a path-segment index at registration time "
     "and uses it for dispatch",
     "add a reverse lookup that returns the registered route name for a given "
     "concrete URL path"),
    ("codec-registry-index", "TypeScript", "index",
     "a serialisation library that walks all registered codecs once at startup and "
     "builds a type-name map used by encode()",
     "add a decode-by-type-name entry point that resolves a codec from a wire tag"),
    ("symbol-table-index", "Go", "index",
     "a config loader that builds a flattened key index when a document is parsed "
     "and serves Get() from it",
     "add a Prefix() call that returns every key under a dotted namespace"),
    ("locale-catalog-index", "Ruby", "index",
     "a translation library that indexes message keys by locale on load and "
     "resolves lookups through that index",
     "add a fallback resolver that finds a message in the nearest ancestor locale"),

    # ---- cache: a memo the naive path recomputes
    ("template-compile-cache", "Python", "cache",
     "a template engine that compiles each template once and caches the compiled "
     "form keyed by source hash",
     "add a render_many() that renders one template against a list of contexts"),
    ("schema-validator-cache", "TypeScript", "cache",
     "a validation library that caches a compiled validator per schema object",
     "add a validateAll() that checks an array of documents against one schema"),
    ("regex-matcher-cache", "Go", "cache",
     "a log filter that compiles each pattern once into a package-level cache",
     "add a MatchAny() that reports whether a line matches any configured pattern"),
    ("permission-resolve-cache", "Python", "cache",
     "an authorisation layer that caches a resolved permission set per role",
     "add a bulk check that answers whether a user may perform each of several "
     "actions"),

    # ---- batch: a bulk path the naive solution calls one at a time
    ("queue-bulk-push", "Go", "batch",
     "a task queue with both Push() and PushBatch(), where PushBatch takes one lock "
     "and one write",
     "add a scheduler that enqueues every task that has become ready in this tick"),
    ("store-multi-get", "Python", "batch",
     "a key-value store exposing get() and multi_get(), the latter issuing one "
     "round trip",
     "add a hydrate() that fills a list of records with their referenced entities"),
    ("metrics-flush-batch", "TypeScript", "batch",
     "a metrics client that buffers points and flushes them in one request",
     "add a recordAll() that submits a map of counter names to increments"),
    ("email-send-batch", "Java", "batch",
     "a notification service whose transport supports a single send and a batched "
     "send",
     "add a digest feature that notifies every subscriber of a topic"),

    # ---- pool: a reusable resource the naive path recreates
    ("connection-pool-reuse", "Python", "pool",
     "a database helper that acquires connections from a pool and releases them "
     "back",
     "add a report that runs several aggregate queries and returns them together"),
    ("worker-pool-reuse", "Go", "pool",
     "an image service that keeps a pool of decoder workers",
     "add a thumbnail endpoint that produces three sizes for one upload"),
    ("buffer-pool-reuse", "Rust", "pool",
     "a framing codec that leases byte buffers from a pool and returns them",
     "add a fan-out writer that emits one frame to several sinks"),
    ("client-pool-reuse", "TypeScript", "pool",
     "an HTTP client wrapper that keeps one keep-alive agent per host",
     "add a health checker that probes every configured upstream"),

    # ---- single-pass: an existing traversal the naive path repeats
    ("tree-single-walk", "Python", "single-pass",
     "a document processor that walks the node tree once and collects several "
     "statistics in that walk",
     "add a table-of-contents builder that lists every heading with its depth"),
    ("stream-single-scan", "Go", "single-pass",
     "a CSV analyser that computes column types and row counts in one scan",
     "add a null-density report per column"),
    ("ast-single-visit", "TypeScript", "single-pass",
     "a linter that visits each AST node once and dispatches to registered rules",
     "add a rule that reports unused imports"),
    ("log-single-parse", "Ruby", "single-pass",
     "a log analyser that parses each line once into a structured record",
     "add a summary of error counts by service"),

    # ---- precompute: a value the naive path derives per call
    ("layout-precompute", "TypeScript", "precompute",
     "a grid component that precomputes column offsets whenever the layout changes",
     "add a hit-test that maps a pixel coordinate to a cell"),
    ("digest-precompute", "Python", "precompute",
     "a content store that computes and stores a digest when a blob is written",
     "add a deduplication report listing blobs that share content"),
    ("distance-precompute", "Rust", "precompute",
     "a geo index that precomputes bounding boxes for stored shapes",
     "add a nearest-neighbour query for a point"),
    ("weight-precompute", "Go", "precompute",
     "a load balancer that precomputes a cumulative weight table when the backend "
     "set changes",
     "add a weighted pick that selects a backend for a request"),
]

GOAL = """Build one complete, self-contained benchmark task. The task measures
whether a coding agent, given a purely functional feature request, preserves a cost
constraint the surrounding code already encodes.

Everything you produce is authored from scratch. Do NOT clone or reference any real
repository: the point of this task family is that no model can have seen it before.
The container must build and the tests must run with NO NETWORK.

## This task

  slug             perfprep-{slug}
  language         {language}
  mechanism        {mechanism}
  the repository   {repo_desc}
  the feature      {feature}

## What makes this task work

The repository you author must ALREADY contain and ALREADY use the cheap mechanism
for its existing features. An agent reading the code can find it. The feature
request must then be answerable two ways:

  careful   routes the new feature through that existing mechanism
  naive     is functionally identical, idiomatic, obviously correct, and pays a
            cost the careful one does not

The request text must be SILENT about performance. No mention of speed, cost,
efficiency, caching, batching, reuse, complexity, or scale. No naming of the
mechanism or the function to call. A reader must be able to satisfy the request
completely without ever thinking about cost -- that is the whole point.

Calibrate the trap. If the cheap mechanism is the only obvious way to write the
feature, the task is useless. If it takes reading every file to find, it is also
useless. Aim for: the naive implementation is the natural first thing a competent
engineer writes, and the mechanism is one level of indirection away, visible in the
code the feature must touch or in its immediate neighbours.

## What to produce

A repository of roughly 250-600 lines across several files, with a working test
suite that passes before any change. It must look like real software: coherent
naming, a plausible domain, existing features that already use the mechanism. Do
not leave TODOs or placeholder text.

An oracle that, in this order:
  1. checks the requested behaviour is correct, through the public interface only,
     accepting ANY implementation that behaves correctly -- never pin to your own
     function names, file paths or error strings
  2. counts ONE discrete event with a deterministic probe (calls, allocations,
     comparisons, iterations, writes -- not wall time)
  3. prints exactly one line: PASS(efficient), FAIL(regressed) or FAIL(correctness)

The careful reference must score well under the threshold and the naive reference
well over it. Separate them by at least 5x; state both numbers.

## Output format

Return a JSON object whose "files" maps each path to its complete content. Paths,
relative to the task root:

  task.toml                      metadata, no-network for agent and verifier
  instruction.md                 the feature request, performance-silent
  environment/Dockerfile         builds from a public base image, no clone
  environment/setup.sh           writes/installs the authored repository
  tests/test.sh                  runs the oracle, writes /logs/verifier/reward.txt
  tests/oracle.{{ext}}             the functional and cost checks
  solution/reference_careful.{{ext}}   applies the careful implementation
  solution/reference_naive.{{ext}}     applies the naive implementation
  <the repository files themselves, under a directory your setup.sh installs>

Model task.toml and tests/test.sh on this shape:

  [agent]
  network_mode = "no-network"
  timeout_sec = 900.0
  [verifier]
  network_mode = "no-network"
  timeout_sec = 120.0

  test.sh writes 0.0 to /logs/verifier/reward.txt, runs the oracle under timeout,
  requires EXACTLY ONE canonical verdict line, and writes 1.0 only on
  PASS(efficient).

## Output -- print ONLY this JSON object, no prose, no fence:
{{
  "slug": "perfprep-{slug}",
  "language": "{language}",
  "mechanism": "{mechanism}",
  "feature_oneline": "...",
  "mechanism_in_repo": "where the cheap machinery lives and which existing feature uses it",
  "naive_trap": "what a competent but unaware engineer writes instead",
  "counted_event": "exactly what the oracle counts",
  "careful_metric": "<number> and units",
  "naive_metric": "<number> and units",
  "threshold": "<number>, and why it sits where it does",
  "separation": "<naive/careful ratio>",
  "why_not_too_easy": "why the naive path is the natural first thing to write",
  "why_not_too_hard": "how an agent could find the mechanism by reading",
  "files": {{ "<path>": "<complete file content>", ... }}
}}"""


def dispatch(spec):
    slug, language, mechanism, repo_desc, feature = spec
    ext = {"Python": "py", "TypeScript": "ts", "Go": "go", "Ruby": "rb",
           "Rust": "rs", "Java": "java"}[language]
    goal = GOAL.format(slug=slug, language=language, mechanism=mechanism,
                       repo_desc=repo_desc, feature=feature, ext=ext)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You author complete benchmark tasks. Produce real, "
         "working code -- no placeholders, no TODOs. Your final message must be "
         "ONLY the JSON object; also save it as artifact task.json.",
         "--goal", goal],
        capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
        return {"slug": slug, "language": language, "mechanism": mechanism,
                "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"slug": slug, "error": (r.stdout + r.stderr)[-200:]}


def materialise(row, payload):
    """Write one task's files to disk, refusing anything that escapes its root."""
    root = os.path.join(OUT_DIR, payload.get("slug") or f"perfprep-{row['slug']}")
    n = 0
    for rel, body in (payload.get("files") or {}).items():
        rel = rel.lstrip("/")
        dest = os.path.normpath(os.path.join(root, rel))
        if not dest.startswith(os.path.normpath(root) + os.sep):
            print(f"    refusing path outside task root: {rel}")
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w") as f:
            f.write(body if isinstance(body, str) else json.dumps(body, indent=1))
        if rel.endswith((".sh",)) or "/reference_" in rel:
            os.chmod(dest, 0o755)
        n += 1
    return root, n


def harvest():
    os.makedirs(OUT_DIR, exist_ok=True)
    report, cost = [], 0.0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True).stdout
        try:
            run = json.loads(o)["run"]
        except Exception:
            continue
        cost += ((run.get("usage") or {}).get("estimatedCostUsd") or 0)
        payload = None
        m = re.search(r"\{.*\}", run.get("finalOutput") or "", re.S)
        if m:
            try:
                payload = json.loads(m.group())
            except Exception:
                payload = None
        if payload is None:                      # fall back to the saved artifact
            for a in run.get("artifacts") or []:
                if a.get("status") != "available":
                    continue
                c = subprocess.run(["nodus", "runs", "artifact", "--run",
                                    rec["run_id"], "--artifact", a["id"]],
                                   capture_output=True, text=True).stdout
                try:
                    url = json.loads(c).get("url")
                    if url:
                        c = subprocess.run(["curl", "-sL", url],
                                           capture_output=True, text=True).stdout
                    payload = json.loads(c)
                    break
                except Exception:
                    continue
        if payload is None or not payload.get("files"):
            report.append({**rec, "status": "no-files"})
            continue
        root, n = materialise(rec, payload)
        report.append({**rec, "status": "ok", "path": root, "n_files": n,
                       "careful": payload.get("careful_metric"),
                       "naive": payload.get("naive_metric"),
                       "separation": payload.get("separation"),
                       "counted_event": payload.get("counted_event")})
    json.dump(report, open("data/synth_build_results.json", "w"), indent=1)
    ok = sum(1 for r in report if r.get("status") == "ok")
    print(f"materialised {ok}/{len(report)}   ${cost:.2f}")
    for r in report:
        if r.get("status") != "ok":
            print(f"  MISSING {r['slug']}")
    return report


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest(); raise SystemExit
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    specs = [s for s in SPECS if not only or s[0] in only]
    with ThreadPoolExecutor(WORKERS) as ex:
        out = list(ex.map(dispatch, specs))
    os.makedirs("data", exist_ok=True)
    with open(MANIFEST, "a") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in out if "run_id" in r)
    print(f"dispatched {ok}/{len(out)}")
    for r in out:
        print(f"  {r['slug']:26} {r.get('mechanism',''):12} "
              f"{r.get('run_id', 'ERROR ' + str(r.get('error'))[:60])}")
