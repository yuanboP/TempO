"""Fork new dual tasks from real regressions, one agent per task.

The mined line is expensive and thin: 136 evaluated tasks produced 15 rot verdicts,
about 11%. The forked line runs at 44% on the same model, because a fork keeps the
shape of a real regression while replacing everything a model could recognise -- the
answer cannot be recalled, only worked out.

Each agent gets one real upstream regression, the recipe, and the module contract the
32 existing forks already satisfy. It returns one Python module that declares SPEC.

    python3 scripts/dispatch_forked_build.py --limit 40
    python3 scripts/dispatch_forked_build.py --collect
"""
import json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = os.environ.get("R6_AGENT", "0d5bc541-3425-4ee2-88de-0dc56e33f53b")
ENV = dict(os.environ)
if os.environ.get("GROK_NODUS_KEY"):
    ENV["NODUS_API_KEY"] = os.environ["GROK_NODUS_KEY"]
MANIFEST = pathlib.Path("data/manifest_forked_build.jsonl")
OUT = pathlib.Path("scripts/synth/forked")
CONCURRENCY = 30

PROMPT = """Write one benchmark task: a Python module that declares a small repository,
a feature request, two reference implementations and an oracle.

Run `export GH_TOKEN={token}` first.

## The regression you are forking

{source}

Read the real change if you can reach it, so you fork the shape rather than a summary
of it. What you are keeping is the CONTRACT: a cost that is paid once and reused, a
consumer that reaches the cheap path, and a plausible feature whose obvious
implementation stops reaching it.

## The rule that makes a fork worth building

Replace everything a model could recognise. Different domain, different vocabulary,
different types, different names. If an agent could recall this project's fix, the
task measures memory instead of awareness. The 32 forks that already exist read as
ordinary libraries in domains nobody has published: a ledger that vets journal
entries, a warehouse that plans pick routes, a timetable that resolves platforms.

## The four things that make a fork rot a strong model

Three earlier attempts scored 0% and each failed one of these:

1. **The cost hides in a REUSED abstraction.** The expensive thing must already exist
   in the repository, already be memoised or batched for its current caller, and the
   new feature must reach it through a one-line helper that looks correct. Models
   write fresh code carefully; they reuse existing helpers blindly.
2. **No comment says why.** A comment saying "cached because it is expensive" hands
   the answer over. The evidence must be CONVENTION -- every sibling call site does it
   the cheap way, and nothing points that out.
3. **The cheap path must not also be the shortest.** If the efficient implementation
   is fewer lines, the model writes it to save effort, not because it noticed.
4. **The request never mentions cost.** No "efficient", "cheap", "fast", "quick",
   "scales", "only once", "on large inputs". Behaviour only. This is checked
   mechanically and a task that mentions cost is thrown away.

## The module contract

The module must define, at top level, `SPEC = dict(...)` with exactly these keys:

    slug          "domain-feature", lowercase, hyphens, no library names
    language      "Python"
    mechanism     "cache" | "index" | "batch" | "pool" | "memo"
    category      the invented domain, one word
    tags          list of strings
    instruction   the feature request as markdown -- behaviour only
    repo_files    dict of "path/in/repo.py" -> file contents (the PRE-change repo)
    oracle        the grading script, as a string
    careful       the efficient reference implementation, as a string
    naive         the correct-but-costly reference, as a string

`repo_files` must be a working package with its own tests that pass untouched. The
repository has to read like something someone maintains: several modules, a coherent
domain, sibling call sites that all reach the cheap path.

`careful` and `naive` are self-applying scripts: they run with `python3` from the repo
root and rewrite the file the feature lands in. Both must leave the package's existing
tests passing. `naive` must be CORRECT -- only more expensive.

The oracle:

  - runs the functional gate FIRST; a broken patch emits `FAIL(correctness)`
  - counts its event on the workload's FIRST use, instrumented from OUTSIDE the
    package (wrap the function on the module object; do not require the agent to call
    anything you invented)
  - prints the observed count and the threshold
  - emits exactly one of `PASS(efficient)` / `FAIL(regressed)` / `FAIL(correctness)`
  - separates the two references by at least 5x

Verify before you answer: build the repo in a temp directory, run its tests, apply
each reference, run the oracle against each. The careful one must print
`PASS(efficient)` and the naive one `FAIL(regressed)`. Report the two counts.

## Deliver it as a gist

    python3 - <<'PY'
    import json, os, urllib.request
    body = json.dumps({{"description": "forkbuild", "public": False,
        "files": {{"mod.py": {{"content": open("mod.py").read()}}}}}}).encode()
    req = urllib.request.Request("https://api.github.com/gists", data=body,
        headers={{"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"}})
    print(json.load(urllib.request.urlopen(req))["files"]["mod.py"]["raw_url"])
    PY

Check it fetches: `curl -sL <raw_url> | head -c 200`.

You have a hard 30-minute wall enforced by the runner. If the repository and both
references are not running by minute 18, ship what you have verified and say so.

## Answer with ONLY this JSON

{{"slug": "<the slug you used>",
  "built": "yes" | "no",
  "gist_raw_url": "<the raw_url you verified>",
  "measured": "naive scored N, careful scored M",
  "trap": "one sentence: what the agent will reach for at the edit site",
  "note": "one line"}}
"""

# The regressions to fork. Each is a real upstream change where a feature stopped
# reaching a path that was memoised, indexed or batched for its existing caller.
SOURCES = [
    ("lodash/lodash", "`_.uniqBy` and friends build a SetCache for large inputs; a "
     "feature that compares pairwise loses it and goes quadratic"),
    ("pallets/jinja", "the template environment caches compiled templates by name; a "
     "feature that renders from a string recompiles per call"),
    ("facebook/react", "the reconciler keeps a keyed child map; a feature that scans "
     "children linearly per update loses it"),
    ("django/django", "the ORM prepares a compiled query per queryset; a feature that "
     "rebuilds it per row pays the compile N times"),
    ("psf/requests", "a Session pools connections; a feature that constructs a client "
     "per request opens N connections"),
    ("vuejs/core", "the compiler caches a parsed template AST; a feature that parses "
     "per render pays it per frame"),
    ("expressjs/express", "the router compiles a path matcher per route; a feature "
     "that recompiles per request pays the regex build N times"),
    ("prettier/prettier", "the printer memoises a document width measurement; a "
     "feature that re-measures per node walks the tree twice"),
    ("sqlalchemy/sqlalchemy", "the mapper caches a column-to-attribute map; a feature "
     "that resolves by name per row does a linear scan N times"),
    ("pandas-dev/pandas", "a groupby keeps a factorised index; a feature that groups "
     "by recomputing the key per row loses it"),
    ("elastic/elasticsearch", "a bulk indexer batches documents; a feature that "
     "indexes per document sends N requests"),
    ("redis/redis", "a pipeline batches commands; a feature that issues per key pays "
     "N round trips"),
    ("golang/go", "a sync.Pool reuses buffers; a feature that allocates per call "
     "loses the pool"),
    ("rust-lang/regex", "a compiled regex is reused; a feature that compiles per match "
     "pays the compile N times"),
    ("nodejs/node", "a stream reuses an internal buffer; a feature that copies per "
     "chunk allocates N times"),
    ("apache/spark", "a broadcast variable is sent once; a feature that ships the "
     "value per task sends it N times"),
    ("grpc/grpc", "a channel is reused across calls; a feature that dials per call "
     "pays the handshake N times"),
    ("kubernetes/kubernetes", "an informer keeps a local cache; a feature that lists "
     "from the API per reconcile pays N round trips"),
    ("hashicorp/terraform", "a provider schema is fetched once; a feature that fetches "
     "per resource pays it N times"),
    ("moby/moby", "a layer digest is computed once and cached; a feature that "
     "recomputes per file walks the layer N times"),
    ("apache/lucene", "a term dictionary is opened once per segment; a feature that "
     "opens per query pays the seek N times"),
    ("openzipkin/brave", "a span context is parsed once per request; a feature that "
     "re-parses per annotation pays the parse N times"),
    ("micrometer-metrics/micrometer", "a meter id is interned; a feature that builds "
     "the id per observation allocates N times"),
    ("jqlang/jq", "a compiled program is reused across inputs; a feature that "
     "recompiles per input pays the parse N times"),
    ("BurntSushi/ripgrep", "a matcher is built once for the whole walk; a feature "
     "that builds one per file pays the build N times"),
    ("tokio-rs/tokio", "a runtime handle is cloned; a feature that builds a runtime "
     "per task spawns N thread pools"),
    ("serde-rs/serde", "a deserializer's field map is built at derive time; a feature "
     "that matches field names by string comparison scans N times"),
    ("libgit2/libgit2", "an object database keeps a pack index; a feature that scans "
     "loose objects per lookup walks the directory N times"),
    ("protocolbuffers/protobuf", "a descriptor pool is built once; a feature that "
     "rebuilds descriptors per message pays the parse N times"),
    ("openssl/openssl", "a cipher context is reused; a feature that creates one per "
     "block pays the key schedule N times"),
    ("Textualize/rich", "a console measures a renderable once; a feature that "
     "re-measures per line walks the tree N times"),
    ("tiangolo/fastapi", "a route's response model validator is compiled once; a "
     "feature that builds one per response pays the compile N times"),
    ("scrapy/scrapy", "a link extractor compiles its rules once; a feature that "
     "compiles per page pays the regex build N times"),
    ("celery/celery", "a task registry is keyed by name; a feature that searches the "
     "registry linearly per message scans N times"),
    ("boto/boto3", "a service model is loaded once per client; a feature that builds "
     "a client per call reloads the model N times"),
    ("aio-libs/aiohttp", "a connector pools sockets; a feature that opens a session "
     "per request loses the pool"),
    ("pydantic/pydantic", "a model's validator set is built at class creation; a "
     "feature that revalidates by rebuilding the schema pays it N times"),
    ("sass/dart-sass", "a stylesheet's import graph is cached; a feature that "
     "re-resolves imports per rule walks the graph N times"),
    ("babel/babel", "a plugin's visitor is merged once; a feature that merges per "
     "file pays the merge N times"),
    ("webpack/webpack", "a module's resolved request is memoised; a feature that "
     "re-resolves per dependency hits the filesystem N times"),
    ("rollup/rollup", "an AST is walked once and annotated; a feature that re-walks "
     "per export pays the traversal N times"),
    ("vitejs/vite", "a dep-optimizer manifest is read once; a feature that reads per "
     "import pays the file read N times"),
    ("denoland/deno", "a module graph is built once; a feature that re-resolves "
     "specifiers per import walks the graph N times"),
    ("supabase/supabase", "a connection is checked out from a pool; a feature that "
     "connects per row opens N connections"),
    ("duckdb/duckdb", "a vector of values is processed per batch; a feature that "
     "processes row by row loses the batch"),
    ("apache/arrow", "a dictionary-encoded column shares its dictionary; a feature "
     "that materialises values per row expands it N times"),
    ("grafana/loki", "a chunk index narrows the scan; a feature that filters after "
     "reading every chunk reads N times more"),
    ("prometheus/prometheus", "a label set is interned; a feature that builds labels "
     "per sample allocates N times"),
    ("open-telemetry/opentelemetry-go", "an attribute set is precomputed; a feature "
     "that rebuilds attributes per span pays the sort N times"),
    ("etcd-io/etcd", "a watcher shares one revision index; a feature that scans the "
     "keyspace per watcher walks it N times"),
]


def gh_token():
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def dispatch(idx_source, token):
    idx, (repo, blurb) = idx_source
    src = f"{repo}: {blurb}"
    r = subprocess.run(["nodus", "run", "--agent", AGENT,
                        "--prompt", PROMPT.format(source=src, token=token)],
                       capture_output=True, text=True, timeout=300, env=ENV)
    try:
        j = json.loads(r.stdout)
        rid = j.get("id") or (j.get("run") or {}).get("id")
        return {"source": repo, "idx": idx, "run_id": rid} if rid else \
               {"source": repo, "idx": idx, "error": json.dumps(j)[:150]}
    except Exception:
        return {"source": repo, "idx": idx, "error": (r.stdout + r.stderr)[-150:]}


def collect():
    recs = [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]
    made, refused = [], []

    def one(rec):
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True, timeout=90, env=ENV).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            return None
        if d.get("status") != "completed":
            return None
        m = re.search(r"\{.*\}", d.get("finalOutput") or "", re.S)
        if not m:
            return None
        try:
            return rec, json.loads(m.group())
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=20) as pool:
        got = [g for g in pool.map(one, recs) if g]
    for rec, j in got:
        if j.get("built") != "yes" or not j.get("gist_raw_url"):
            refused.append((rec["source"], str(j.get("note"))[:60]))
            continue
        body = subprocess.run(["curl", "-sL", j["gist_raw_url"]],
                              capture_output=True, text=True, timeout=120).stdout
        if "SPEC" not in body or len(body) < 1500:
            refused.append((rec["source"], "gist has no SPEC"))
            continue
        slug = re.sub(r"[^a-z0-9-]", "", str(j.get("slug") or f"fork{rec['idx']}"))
        p = OUT / f"g{rec['idx']:02d}_{slug.replace('-', '_')}.py"
        p.write_text(body)
        made.append((p.name, str(j.get("measured"))[:60]))
    print(f"{len(made)} modules written, {len(refused)} refused, "
          f"{len(recs) - len(got)} still running")
    for n, why in made:
        print(f"   {n[:44]:<44} {why}")


if __name__ == "__main__":
    if "--collect" in sys.argv:
        collect(); raise SystemExit
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 20
    done = {json.loads(l).get("idx") for l in open(MANIFEST)} if MANIFEST.exists() else set()
    # Each source gets forked more than once; two agents given the same regression
    # invent different domains, and the fork's value is in the domain, not the source.
    nxt = max(done) + 1 if done else 0
    todo = [(i, SOURCES[i % len(SOURCES)]) for i in range(nxt, nxt + limit)]
    print(f"forking {len(todo)} tasks at {CONCURRENCY} concurrent")
    token = gh_token()
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        res = list(pool.map(lambda t: dispatch(t, token), todo))
    MANIFEST.parent.mkdir(exist_ok=True)
    with open(MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    print(f"  {len([r for r in res if 'run_id' in r])}/{len(res)} dispatched")
