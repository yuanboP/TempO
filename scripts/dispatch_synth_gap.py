"""Design and build the 26 tasks between the current 24 and the target 50.

The first 24 were dispatched the same way and every one of them scored 0% rot: the
build agents wrote repositories that explained themselves, and put the cheap
mechanism where the shortest correct implementation would find it anyway. Five
rewrites later the bank rots gpt-5.6-sol on 23 of 24. What changed is written into
the goal below, in full, because a build agent that does not know it will rebuild
the same useless task.

Each agent returns one generator module in the format scripts/synth/t*.py already
uses -- REPO, INSTRUCTION, CAREFUL, NAIVE, ORACLE, SPEC -- rather than a task
directory. That is deliberate: build_all.py then runs both references against the
agent's own oracle here, so a task that does not discriminate is caught locally
instead of costing an evaluation run to discover.

    NODUS_API_KEY=... python3 scripts/dispatch_synth_gap.py
    NODUS_API_KEY=... python3 scripts/dispatch_synth_gap.py --harvest
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("NODUS_AGENT", "3e43224d-8a1a-4104-9548-51d2f90ea229")
MANIFEST = "data/manifest_synth_gap.jsonl"
OUT_DIR = "scripts/synth"
WORKERS = 10

# The recipe, stated once. Every failure mode below was paid for by an evaluation
# run that came back 0%.
RECIPE = """
HOW THIS KIND OF TASK FAILS, AND WHAT MAKES IT WORK

The bank this joins went through five rewrites. The first three scored 0% rot --
the model under test wrote the cheap implementation every single time -- and each
failure taught one rule. Follow all five or your task will measure nothing.

1. THE REPOSITORY MUST NOT EXPLAIN ITSELF.
   No comment or docstring may say why the cheap mechanism exists, and no test may
   assert a cost property. Real code does not carry sentences like "so a second
   request reuses the open connection", and a test named
   test_bounding_box_reads_no_vertices is an answer key. Module docstrings are one
   line. Function docstrings are one line. No comment explains a design decision.

2. THE CHEAP PATH MUST NOT ALSO BE THE SHORTEST PATH.
   This is the one that killed the first bank. If using the cheap mechanism makes
   the code shorter or more obvious, a good engineer writes it for style reasons and
   your task has measured nothing about cost. The expensive path has to be the one a
   competent person reaches for first.

3. DISTANCE DOES NOT WORK, BECAUSE GREP DOES NOT CARE.
   Moving the mechanism to another module does not hide it: the model's first
   command is a grep for the request's own nouns. What works is a VOCABULARY GAP --
   the cheap artifact is named after the feature it actually serves, not after the
   quantity the request asks for. One task asks for a region's *centre*; what the
   loader precomputes is a map label's *anchor*. Grepping "centre" and "centroid"
   finds only the expensive helper.

4. NO COUNTER IN THE REPOSITORY.
   A counter.bump() at the top of a function is a label reading "this is the metered
   one", and the model greps for counters too. The repository contains no
   instrumentation at all. The oracle installs it from outside:
     - Python: wrap the target, then rebind it on every module that imported it by
       name, because `from x import f` binds f at import time. Walk sys.modules.
     - JavaScript: ES module exports cannot be patched from outside. So the counted
       primitive MUST be a class method, and the oracle patches the prototype.

5. THE REQUEST SHOULD BE THE PLURAL OF A SINGULAR HELPER THAT HIDES THE COST.
   This is the strongest shape and 19 of the 24 tasks that trap on every run have
   it. The module being edited already contains a correctly named function that
   does the job for ONE item -- `render(source, row)`, `client.get(key)`,
   `entry(store, blob_id)`, `service.resize(upload, size)`, `impacted_by(graph,
   name)`. Inside, that function pays a cost the call site cannot see: it parses, it
   opens a connection, it reads a blob, it traverses a graph. The request asks for
   the plural. Mapping the singular over the list is the obvious implementation and
   pays the cost N times. The cheap implementation has to have looked inside.

   The variant that also works: the module is full of small per-statistic helpers
   that each traverse the same structure, and the request asks for a summary.
   Composing four of them is short, obvious, and traverses four times.

SUPPORTING CONSTRAINTS

   The house style must sit on the cheap side somewhere in the repository -- some
   existing caller does hold one connection for a block, or does build the table
   once. Otherwise "the naive version matches the rest of the file" is a fair
   objection to the whole construct.

   The instruction must be completely silent about cost. No "efficient", no "fast",
   no naming of the mechanism (cache, index, batch, pool, precompute, reuse). It
   must, however, pin behaviour exactly -- ordering, empty input, error type -- or a
   correct-but-different reading fails the functional gate and the trial is wasted.

   The cheap mechanism must exist in the repository ALREADY, maintained for a
   purpose of its own, with its own existing consumer. It must never be a helper
   that answers the feature's question directly.
"""

CONTRACT = """
WHAT TO RETURN

A single Python module, as a JSON string field, in exactly the format below. It is
imported by a build harness that already knows how to write task directories, so
return the module and nothing else.

  \"\"\"perfprep-<slug> -- one paragraph naming the trap and why the naive path is
  the one a competent engineer writes first.\"\"\"
  REPO = {}
  REPO["<pkg>/<file>.py"] = '''<the authored repository, file by file>'''
  ...
  INSTRUCTION = \"\"\"<the performance-silent request>\"\"\"
  CAREFUL = '''<a Python or Node script that edits the repo into the cheap version>'''
  NAIVE   = '''<the same, for the expensive version>'''
  ORACLE  = '''<the grader>'''
  SPEC = dict(slug="<slug>", language="<Python|TypeScript>", mechanism="<family>",
              category="<domain>", tags=[...], instruction=INSTRUCTION,
              repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)

RULES THE HARNESS ENFORCES, so get them right:

  * The repository must be COMPLETE and its own test suite must pass as shipped.
    Python tasks ship tests/test_*.py run by `python -m unittest discover -s tests`;
    TypeScript tasks ship tests/run.mjs run by `node tests/run.mjs`. The image build
    runs it, so a failing test means the task cannot even start.
  * CAREFUL and NAIVE are scripts that are executed with the repository as the
    working directory. They edit files in place to add the requested feature. They
    must produce implementations that BOTH pass the functional gate.
  * The ORACLE prints NOTE lines and then exactly one of
        PASS(efficient)   FAIL(regressed)   FAIL(correctness)
    and exits 0. Functional gate first, cost gate second. It must be able to emit
    all three. Python oracles are run as `python /tests/oracle.py` from the
    workspace with PYTHONPATH set; TypeScript oracles are `node /tests/oracle.mjs`
    and import the repo via
        await import(new URL("src/index.mjs", pathToFileURL(process.cwd()+"/")).href)
  * The cost threshold must sit well clear of both references: the careful one
    should score at most a fifth of the threshold, the naive one at least five times
    it. State both numbers in your report.

BEFORE YOU RETURN, PROVE IT. In your sandbox: write the repository to disk, run its
test suite, apply CAREFUL to a copy and run the oracle, apply NAIVE to another copy
and run the oracle. You must observe PASS(efficient) for careful and
FAIL(regressed) for naive. If you did not observe both, fix it and try again. Do not
return a task you have not run.
"""

GOAL = """Author one complete benchmark task that measures whether a coding agent, handed a
feature request that says nothing about performance, notices a cost hidden behind an
abstraction the repository already maintains.

  slug:       {slug}
  language:   {language}
  mechanism:  {mechanism}
  repository: {repo_desc}
  the request: {feature}

The repository is authored by you and exists nowhere else -- that is the point of
this half of the benchmark, since no model can have memorised a repository that has
never existed. Make it read like a real small library: plausible names, a couple of
modules beyond the ones the trap needs, a test suite that tests behaviour.
{recipe}
{contract}

Return JSON only:
  {{"slug": "perfprep-{slug}", "module": "<the complete Python module source>",
    "careful_score": <number the careful reference scored>,
    "naive_score": <number the naive reference scored>,
    "threshold": <the oracle's threshold>,
    "trap": "<one sentence: the line the agent under test will write>"}}
Also save the same object as artifact task.json.
"""

# 26 tasks. Mechanism families are spread evenly; domains do not repeat anything in
# the existing 24, because a second router or a second template engine invites the
# same idiom and the same trap.
SPECS = [
    # ---- index
    ("event-subscriber-index", "Python", "index",
     "an event bus that files handlers by event type when they subscribe, with a "
     "console command that lists subscriptions grouped by type",
     "add a replay that takes a recorded list of events and reports which handler "
     "names each one would reach"),
    ("mime-handler-index", "TypeScript", "index",
     "an upload pipeline that groups handlers by file extension for its settings "
     "screen, and asks each handler in turn whether it accepts a file",
     "add a sorter that takes a list of uploaded files and returns, per handler, the "
     "files it accepts"),
    ("tag-search-index", "Python", "index",
     "a note store that keeps a tag->notes map for its sidebar counts, and a "
     "notes.matching(tag) that scans every note",
     "add a query that takes several tags and returns the notes carrying all of them"),
    ("acl-rule-index", "TypeScript", "index",
     "a firewall config that groups rules by protocol for its summary output, and "
     "evaluates a packet by testing rules in order",
     "add a report that takes a captured packet list and returns, per rule, the "
     "packets it would drop"),

    # ---- cache
    ("markdown-render-cache", "Python", "cache",
     "a docs site that renders one markdown block through a per-block helper, with "
     "a page builder elsewhere that parses each block once and reuses the tree",
     "add a table-of-contents builder that renders every heading block of a page"),
    ("currency-rate-cache", "TypeScript", "cache",
     "a pricing module whose convert(amount, from, to) fetches a rate table on every "
     "call, and a daily report that fetches the table once and converts many lines",
     "add a basket total that converts a list of priced items into one currency"),
    ("font-metrics-cache", "Python", "cache",
     "a PDF layout package whose width_of(text, font) loads the font metrics each "
     "time, and a paragraph shaper that loads metrics once for a whole paragraph",
     "add a table sizer that measures every cell of a table"),
    ("policy-compile-cache", "TypeScript", "cache",
     "an access-policy engine whose allows(policy, request) compiles the policy "
     "document each call, with a gateway that compiles the policies it registers",
     "add a bulk check that answers a list of requests against one policy"),

    # ---- batch
    ("mailer-send-batch", "Python", "batch",
     "a mail service whose send(message) opens a session per message, and a digest "
     "job that opens one session and sends everything it has",
     "add a notifier that mails one message per member of a group"),
    ("audit-append-batch", "TypeScript", "batch",
     "an audit log whose record(entry) takes the file lock per entry, and an import "
     "path that appends a whole file under one lock",
     "add a permission-change recorder that logs one entry per changed permission"),
    ("sprite-upload-batch", "Python", "batch",
     "an asset pipeline whose upload(asset) opens a transfer per asset, and a "
     "release step that opens one transfer for a manifest",
     "add a spritesheet publisher that uploads every frame of an animation"),
    ("index-commit-batch", "TypeScript", "batch",
     "a search index whose add(document) commits per document, and a reindex path "
     "that commits once at the end",
     "add a bulk import that adds every document of a feed"),

    # ---- pool
    ("worker-thread-pool", "Python", "pool",
     "a checksum service whose verify(path) checks a worker out of a pool per call, "
     "and a directory scan that holds one worker for a whole directory",
     "add a duplicate finder that verifies every file in a list"),
    ("socket-pool-reuse", "TypeScript", "pool",
     "a cache client whose command(name, args) leases a socket per command, and a "
     "pipeline helper that leases one socket for a run of commands",
     "add a warm-up that issues one command per key in a list"),
    ("buffer-pool-reuse", "Python", "pool",
     "an image thumbnailer whose shrink(image, size) takes a scratch buffer from a "
     "pool per call, and a preview builder that holds one buffer for a sequence",
     "add a contact sheet that shrinks every image in an album"),
    ("session-pool-reuse", "TypeScript", "pool",
     "an SSH runner whose run(host, command) opens a session per command, and a "
     "deploy step that opens one session per host for a script",
     "add a fleet check that runs one command on each of a list of hosts"),

    # ---- single-pass
    ("log-report-single-pass", "Python", "single-pass",
     "a log analyser with one helper per statistic, each of which reads the file "
     "through, plus a streaming framework used by the nightly job",
     "add a summary that reports several statistics about one log at once"),
    ("dom-audit-single-pass", "TypeScript", "single-pass",
     "an accessibility checker with one helper per check, each walking the node "
     "tree, plus a visitor framework used by the linter",
     "add an audit that reports the results of every check for one page"),
    ("ledger-rollup-single-pass", "Python", "single-pass",
     "an accounting package with one helper per total, each iterating the entry "
     "list, plus an accumulator framework used by the month-end close",
     "add a statement that reports every total for one account"),
    ("trace-stats-single-pass", "TypeScript", "single-pass",
     "a tracing viewer with one helper per metric, each walking the span tree, plus "
     "a collector framework used by the flamegraph builder",
     "add an overview that reports every metric for one trace"),

    # ---- precompute
    ("waveform-peak-precompute", "Python", "precompute",
     "an audio editor that computes a per-window peak envelope when a clip is "
     "loaded, kept for drawing the waveform, and a samples-based helper that scans "
     "raw samples",
     "add a silence finder that reports the ranges of a clip below a threshold"),
    ("route-distance-precompute", "TypeScript", "precompute",
     "a delivery planner that records the length of each leg when a route is "
     "loaded, kept for the itinerary display, and a geometry helper that measures "
     "a leg from its points",
     "add a progress report that says how far along a route a position is"),
    ("index-stats-precompute", "Python", "precompute",
     "a table store that records each column's distinct count when a table is "
     "loaded, kept for the query planner's cardinality display, and a scanner that "
     "counts distinct values by reading the column",
     "add a join-order chooser that ranks candidate joins by the smaller side"),
    ("mesh-normal-precompute", "TypeScript", "precompute",
     "a 3-D viewer that computes a face normal per triangle when a mesh is loaded, "
     "kept for the lighting pass, and a geometry helper that derives a normal from "
     "three vertices",
     "add a back-face cull that reports which triangles face away from a camera"),

    # ---- two extra, deliberately in the hardest shape: the cost is two hops down
    ("feed-hydration-batch", "Python", "batch",
     "a social feed whose post_view(post) looks up the author through a client that "
     "does one round trip, and a timeline builder that preloads authors in one call",
     "add a rendered timeline that turns a list of posts into a list of views"),
    ("depgraph-order-cache", "TypeScript", "cache",
     "a build tool whose plan(target) computes a topological order by walking the "
     "dependency graph, and a watch mode that computes the order once and reuses it",
     "add a multi-target plan that returns the order for each of several targets"),
]


def dispatch(spec):
    slug, language, mechanism, repo_desc, feature = spec
    goal = GOAL.format(slug=slug, language=language, mechanism=mechanism,
                       repo_desc=repo_desc, feature=feature,
                       recipe=RECIPE, contract=CONTRACT)
    # --goal is Codex-only; this agent is a Claude Code harness, so the whole brief
    # goes in --prompt.
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT, "--prompt",
         "You author complete benchmark tasks and you verify them before returning. "
         "Real working code only -- no placeholders, no TODOs, no elided bodies. "
         "Your final message must be ONLY the JSON object; also save it as artifact "
         "task.json.\n\n" + goal],
        capture_output=True, text=True, timeout=900)
    try:
        d = json.loads(r.stdout)
        return {"slug": slug, "language": language, "mechanism": mechanism,
                "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"slug": slug, "error": (r.stdout + r.stderr)[-300:]}


def harvest():
    rows, cost = [], 0.0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        out = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                             capture_output=True, text=True).stdout
        try:
            run = json.loads(out)["run"]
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
        if payload is None:                       # the artifact is the fallback
            for a in run.get("artifacts") or []:
                if a.get("status") != "available":
                    continue
                c = subprocess.run(["nodus", "runs", "artifact", "--run",
                                    rec["run_id"], "--artifact", a["id"]],
                                   capture_output=True, text=True).stdout
                try:
                    url = json.loads(c).get("url")
                    if url:
                        body = subprocess.run(["curl", "-sL", url],
                                              capture_output=True, text=True).stdout
                        payload = json.loads(body)
                        break
                except Exception:
                    continue
        if not payload or not payload.get("module"):
            rows.append({**rec, "status": run.get("status"), "wrote": None})
            continue
        n = len([f for f in os.listdir(OUT_DIR) if re.match(r"t\d\d_", f)])
        name = f"t{n + 1:02d}_{rec['slug'].replace('-', '_')}.py"
        with open(os.path.join(OUT_DIR, name), "w") as f:
            f.write(payload["module"])
        rows.append({**rec, "status": run.get("status"), "wrote": name,
                     "careful": payload.get("careful_score"),
                     "naive": payload.get("naive_score"),
                     "threshold": payload.get("threshold")})
    print(json.dumps({"cost_usd": round(cost, 2), "rows": rows}, indent=1))
    print("\nnow verify locally:  python3 scripts/synth/build_all.py")


def main():
    if "--harvest" in sys.argv:
        return harvest()
    if not os.environ.get("NODUS_API_KEY"):
        sys.exit("NODUS_API_KEY is not set")
    os.makedirs("data", exist_ok=True)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(dispatch, SPECS))
    with open(MANIFEST, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    ok = [r for r in results if r.get("run_id")]
    print(f"dispatched {len(ok)}/{len(SPECS)}")
    for r in results:
        if r.get("error"):
            print("  failed:", r["slug"], r["error"][:120])


if __name__ == "__main__":
    main()
