"""Stage-1a: fan out 10 Nodus agents (codex + kindle-alpha-api) to HUNT candidate
open-source libraries whose MAJOR-VERSION updates required an instrumental
architecture/perf refactor. Library-level only — NOT commit-level (search space
too big). Each agent owns one mutually-exclusive lane to avoid collision, and
finds libraries itself within that lane. Writes data/manifest_libhunt.jsonl.

Design context is embedded in the prompt (agents don't need repo access to name
libraries); desktop-mount is deferred to stage-2 deep-dig.
"""
import json, subprocess, sys

AGENT = "76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4"  # codex + kindle-alpha-api, conc=80

# 10 mutually-exclusive lanes. Each is a HUNTING GROUND, not a fixed list —
# the example anchors just disambiguate the lane; the agent finds more itself.
LANES = {
 "web-backend":        "web backend frameworks & application servers (e.g. Django, Rails, Laravel, Spring, Phoenix, NestJS, FastAPI, ASP.NET)",
 "frontend-ui":        "frontend UI frameworks & rendering libraries (e.g. React, Vue, Svelte, Angular, SolidJS, Preact, Ember)",
 "js-build":           "JS/TS build tools, bundlers, transpilers (e.g. webpack, Rollup, esbuild, Vite, Parcel, SWC, Babel, Turbopack)",
 "databases":          "databases & storage / KV engines (e.g. PostgreSQL, SQLite, Redis, MySQL, DuckDB, etcd, RocksDB, ClickHouse)",
 "data-engines":       "data-processing / query / dataframe engines (e.g. Polars, Apache Arrow, DataFusion, Dask, pandas, Spark, Presto)",
 "runtimes-compilers": "readable language runtimes, interpreters & compilers — e.g. TypeScript, Deno, Bun, Ruby MRI, CPython, PHP, Go toolchain (NOT llvm/gcc/v8)",
 "orchestration-iac":  "container orchestration, IaC & config management (e.g. Kubernetes, Terraform, Ansible, containerd, Nomad, Helm, Pulumi)",
 "networking-proxies": "web servers, proxies, load balancers, RPC (e.g. nginx, Envoy, Caddy, HAProxy, Traefik, gRPC, Netty)",
 "messaging-streaming":"message queues, streaming & event systems (e.g. Kafka, RabbitMQ, NATS, Pulsar, Redpanda, Celery)",
 "devtools-cli":       "developer CLI tools, VCS & package managers (e.g. Git, ripgrep, jq, Cargo, npm, pip/poetry, Homebrew, Neovim)",
}

CONTEXT = """We are building a benchmark that tests whether an AI coding agent, given only a \
high-level FEATURE goal (the kind of thing a product owner or user would ask for), will \
AUTONOMOUSLY perform the instrumental ARCHITECTURE refactor that a skilled engineer would — \
instead of bolting the feature onto an aging structure. Ground truth comes from REAL \
major-version updates of open-source libraries: to deliver some major-version feature/goal, \
the maintainers restructured a subsystem (often for performance, or to remove an architectural \
bottleneck). Later we give an agent the PRE-refactor codebase + the feature goal, and check \
whether it re-derives the maintainers' architectural change. So we want major-version updates \
where (a) there was a clear feature/goal a USER would ask for, and (b) delivering it well \
REQUIRED a non-trivial architecture/performance refactor the maintainers actually did."""

GOAL = """{context}

# Your task
Your lane is: **{lane_key}** — {lane_desc}

Find 5-8 candidate libraries **in THIS lane only** whose a MAJOR-VERSION update required an
instrumental architecture or performance refactor (as described above). Find them yourself —
the examples above are just to fix the lane; include others you know in the same lane. Do NOT
include libraries from other lanes.

## Rules
- Library-level ONLY. Identify WHICH major version the refactor landed in. Do NOT dig into
  individual commits or PRs (that search is too large for now). Name the version boundary.
- Prefer refactors that were PERFORMANCE- or ARCHITECTURE-driven (rewrote a core for speed,
  split a monolith, removed an O(n) bottleneck, replaced an execution engine, changed a data model).
- Prefer codebases an agent could actually READ and BUILD: medium-sized, healthy ecosystem.
  AVOID giant hard-to-read codebases (pytorch, tensorflow, llvm, gcc, chromium, v8, linux
  kernel, and similar multi-million-line C/C++).
- You MAY use shell/python with network for LIGHT verification (fetch a GitHub release page or
  changelog). Keep it light — do NOT clone repos, do NOT enumerate commits.

## Output — print ONLY a JSON array (no prose, no markdown fence), one object per library:
[{{
  "library": "name",
  "lane": "{lane_key}",
  "language": "primary language",
  "major_version": "version where the refactor landed + the prior version (e.g. 'React 16 (from 15)')",
  "refactor_oneline": "the architecture/perf change the maintainers made",
  "feature_trigger": "the user-facing feature/goal it was done FOR",
  "driver": "performance | architecture | both | other",
  "readability": "high|med|low — can an agent read/navigate this codebase",
  "buildability_guess": "high|med|low + short why — can the PRE-refactor version still build today",
  "contamination": "high|med|low — how well-known this specific refactor is",
  "divergence_note": "one line: would a naive agent likely bolt-on instead of restructure? why it's a good test",
  "source": "url to release notes / RFC / blog / changelog"
}}]
"""

def dispatch(lane_key, lane_desc):
    goal = GOAL.format(context=CONTEXT, lane_key=lane_key, lane_desc=lane_desc)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a precise research assistant. Complete the goal. Your final message must be ONLY the JSON array — no prose, no markdown fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
        run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"lane": lane_key, "error": (r.stdout + r.stderr)[-200:]}
    return {"lane": lane_key, "run_id": run_id}

if __name__ == "__main__":
    only = sys.argv[1:] or list(LANES)
    with open("data/manifest_libhunt.jsonl", "a") as mf:
        for lane in only:
            rec = dispatch(lane, LANES[lane])
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{lane:22} -> {rec.get('run_id','ERROR: '+rec.get('error',''))}", flush=True)
