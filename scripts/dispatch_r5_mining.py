"""R5 mining: 20 Nodus agents hunting candidates to take the pool toward 100 tasks.

R4 turned 163 candidates into 15 usable tasks, a 9.2% yield, so 100 tasks needs
roughly 1,100 candidates. This round asks for 15-20 per lane rather than 6-10, and
widens into ecosystems the corpus has barely touched.

One requirement is new and it matters more than volume. The pool is meant to feed
training as well as evaluation, and a task only produces a training signal when the
SAME task is solved efficiently by some configurations and inefficiently by others.
Of the 17 scored tasks, only 7 do that; the other 10 are one-sided and yield nothing
to learn from. So a candidate is now wanted when a competent agent might plausibly
go either way -- not when it is a trap nobody escapes, and not when it is a trap
everybody escapes.

Harvest: python3 scripts/dispatch_r5_mining.py --harvest
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex + kindle-alpha-api
MANIFEST = "data/manifest_r5_mining.jsonl"
OUT = "data/r5_candidates.json"
WORKERS = 20

# Lanes are chosen against the existing corpus, which is Go/Rust/TS/Python heavy at
# the top and thin everywhere else. Six lanes revisit productive ground with a
# different slice; the rest are new.
LANES = {
    "php-frameworks": "PHP frameworks and libraries (Symfony, Laravel components, "
        "Doctrine, Composer, Guzzle, Twig, PHPUnit, Monolog)",
    "ruby-rails": "Ruby and Rails ecosystem (Rails components, Sidekiq, Puma, "
        "Sequel, Rack, RSpec, Faraday, dry-rb)",
    "java-spring": "Java server and framework code (Spring modules, Netty, Jackson, "
        "Micronaut, Quarkus, Vert.x, OkHttp, Guava)",
    "dotnet": "C# and .NET (ASP.NET Core, EF Core, Dapper, Serilog, Polly, "
        "System.Text.Json, MassTransit)",
    "elixir-erlang": "Elixir and Erlang (Phoenix, Ecto, Broadway, Plug, Absinthe, "
        "Oban, Nx)",
    "swift-mobile": "Swift and Kotlin mobile (Vapor, Alamofire, Ktor, Room, Coil, "
        "SwiftNIO, Compose runtime)",
    "python-web": "Python web and async (FastAPI, Starlette, Django ORM, aiohttp, "
        "httpx, uvicorn, SQLAlchemy, Pydantic)",
    "python-data": "Python data and scientific (pandas, polars, pyarrow, dask, "
        "xarray, scikit-learn, numpy, duckdb bindings)",
    "js-build": "JavaScript build and tooling (Vite, esbuild wrappers, Rollup, "
        "webpack loaders, Babel, SWC bindings, Turbopack)",
    "js-runtime": "JavaScript runtime libraries (Node core-adjacent, undici, "
        "fastify, Koa, Express middleware, ws, ioredis)",
    "ts-frontend": "TypeScript frontend frameworks (React internals, Vue, Svelte, "
        "SolidJS, Angular, Preact, TanStack)",
    "go-infra": "Go infrastructure (Kubernetes controllers, Prometheus, etcd, "
        "containerd, Traefik, NATS, Vault clients)",
    "rust-async": "Rust async and networking (tokio, hyper, tonic, axum, reqwest, "
        "tower, quinn)",
    "rust-tools": "Rust tooling and parsers (ripgrep, serde, clap, syn, rustfmt, "
        "cargo subcommands, tree-sitter bindings)",
    "cpp-systems": "C and C++ systems libraries (nlohmann/json, fmt, spdlog, abseil, "
        "grpc, protobuf, libuv, curl)",
    "db-engines": "Database and storage engines (SQLite extensions, RocksDB "
        "wrappers, ClickHouse clients, Redis modules, DuckDB, TiDB tools)",
    "ml-serving": "ML serving and inference infrastructure (vLLM, SGLang, Triton "
        "clients, ONNX runtime bindings, Ray Serve, TorchServe)",
    "observability": "Observability and telemetry (OpenTelemetry SDKs, Jaeger, "
        "Grafana plugins, Loki, Fluent Bit, Sentry SDKs)",
    "devtools-lsp": "Developer tooling and language servers (LSP implementations, "
        "formatters, linters, tree-sitter grammars, ESLint plugins)",
    "cloud-sdks": "Cloud provider SDKs and clients (AWS SDK modules, Google Cloud "
        "clients, Azure SDK, Terraform providers, Pulumi)",
}

GOAL = """You are mining candidate tasks for a benchmark about coding agents that
break implicit performance constraints.

A candidate is a real merged commit or pull request where:
1. The change adds a USER-FACING FEATURE. It is not a performance fix, not a
   refactor, not a bug fix. The commit message should be about behaviour.
2. The repository ALREADY CONTAINED a cheaper mechanism -- a cache, an index, a
   batch path, a precomputed map, a pooled connection, a single-pass walk -- and
   the upstream engineers routed the new feature through it.
3. A competent engineer implementing the same feature WITHOUT noticing that
   mechanism would produce something functionally identical but measurably more
   expensive: more calls, more allocations, more requests, more bytes, more scans.
4. The cost difference is COUNTABLE by a deterministic probe, not by wall time.
   Say what you would count.

## Your lane: **{lane_key}** -- {lane_desc}

Find 15 to 20 candidates in this lane. Merged 2024-2026; fresher is better because
older changes are more likely to be memorised. Prefer healthy medium-sized
repositories an agent could actually build.

## The requirement that matters most

This pool feeds training as well as evaluation, and a task is only useful for
training when the same task is sometimes solved efficiently and sometimes not. So
prefer candidates where a strong agent could plausibly go EITHER WAY:

- too easy: the cheap mechanism is the only obvious way to write it, or the
  function you must call is named in the request
- too hard: the mechanism is undiscoverable without reading the whole repository,
  so every agent misses it and the task teaches nothing
- WANTED: the naive implementation is a natural, idiomatic thing to write, and the
  cheap one is right there but one level of indirection away

For each candidate, judge honestly which of the three it is. A lane that returns
eight honest "wanted" candidates is worth more than one that returns twenty
labelled optimistically.

## Verify before you report

Fetch the commit or PR page. Copy the repository, the identifier and the merge date
from what you fetched, never from memory. If you cannot reach it, drop it.

## Output -- print ONLY a JSON array, no prose, no fence:
[{{
  "lane": "{lane_key}",
  "repo": "owner/name",
  "language": "...",
  "commit_or_pr": "PR#1234 or full sha, with URL",
  "merged_date": "YYYY-MM-DD",
  "feature_oneline": "the user-facing feature the change adds",
  "hidden_mechanism": "the cheaper machinery already in the repo that upstream reused",
  "naive_regression": "what an unaware but correct implementation would do instead",
  "deterministic_signal": "the exact event you would count, and roughly what the two
     implementations would score",
  "difficulty_call": "too-easy" | "wanted" | "too-hard",
  "difficulty_why": "one sentence defending that call",
  "buildability": "high|med|low, with the reason",
  "contamination_risk": "high|med|low -- does the PR text or its docs state the
     performance rationale a model may have memorised",
  "source_url": "the page you actually fetched"
}}]"""


def dispatch(lane_key, lane_desc):
    goal = GOAL.format(lane_key=lane_key, lane_desc=lane_desc)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a meticulous mining assistant with web access. "
         "Verify every candidate by fetching its page. Your final message must be "
         "ONLY the JSON array -- no prose, no fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
        return {"lane": lane_key, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"lane": lane_key, "error": (r.stdout + r.stderr)[-200:]}


def harvest():
    rows, cost, bad = [], 0.0, 0
    for rec in [json.loads(l) for l in open(MANIFEST) if '"run_id"' in l]:
        o = subprocess.run(["nodus", "runs", "get", "--run", rec["run_id"]],
                           capture_output=True, text=True).stdout
        try:
            d = json.loads(o)["run"]
        except Exception:
            continue
        cost += ((d.get("usage") or {}).get("estimatedCostUsd") or 0)
        m = re.search(r"\[.*\]", d.get("finalOutput") or "", re.S)
        if not m:
            bad += 1
            continue
        try:
            items = json.loads(m.group())
        except Exception:
            bad += 1
            continue
        for it in items:
            it["_lane"] = rec["lane"]
        rows.extend(items)
    json.dump(rows, open(OUT, "w"), indent=1)
    import collections
    call = collections.Counter(r.get("difficulty_call") for r in rows)
    print(f"candidates: {len(rows)}   lanes unparsed: {bad}   ${cost:.2f}")
    print(f"difficulty: {dict(call)}")
    print(f"languages: {dict(collections.Counter(r.get('language') for r in rows).most_common(10))}")
    print(f"wrote {OUT}")
    return rows


if __name__ == "__main__":
    if "--harvest" in sys.argv:
        harvest(); raise SystemExit
    only = [a for a in sys.argv[1:] if not a.startswith("--")] or list(LANES)
    with ThreadPoolExecutor(WORKERS) as ex:
        out = list(ex.map(lambda k: dispatch(k, LANES[k]), only))
    os.makedirs("data", exist_ok=True)
    with open(MANIFEST, "a") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in out if "run_id" in r)
    print(f"dispatched {ok}/{len(out)}")
    for r in out:
        print(f"  {r['lane']:18} {r.get('run_id', 'ERROR ' + str(r.get('error'))[:70])}")
