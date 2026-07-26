"""R4 large-scale mining: 20 concurrent nodus agents, each owns a fresh ecosystem lane
NOT covered by the existing 81-library corpus. Each finds hidden-cost-contract commits:
a user-facing feature whose merged fix quietly reuses/preserves an efficient mechanism
(cache/index/single-pass/premap/batch), where a naive functional implementation would
silently regress. Writes data/manifest_r4_candidates.jsonl (run ids); harvest separately.
"""
import json, subprocess, sys

AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"  # codex + kindle-alpha-api, high concurrency

# 20 lanes, deliberately in ECOSYSTEMS/LANGUAGES under-represented in the 81-lib corpus.
# The corpus is JS/Python/Java heavy; R4 pushes into Go, Rust, Ruby, C#, PHP, Elixir,
# Swift, Kotlin, Scala, systems, and sub-domains not yet mined.
LANES = {
 "go-web":          "Go web frameworks & HTTP stacks (Gin, Echo, Fiber, Chi, Buffalo, fasthttp, gorilla) — NOT caddy",
 "go-data":         "Go data/db/cache libs (bbolt, badger, groupcache, ristretto, sqlc, ent, gorm, pgx)",
 "rust-web":        "Rust web/async (axum, actix-web, tower, hyper, tokio, tonic) — NOT reqwest",
 "rust-data":       "Rust data/serde/parsing (serde, polars, sqlx, sea-orm, nom, arrow-rs)",
 "ruby-rails-adj":  "Ruby gems beyond core Rails (Sidekiq, Puma, Sequel, Grape, dry-rb, RSpec, Faraday)",
 "csharp-dotnet":   "C#/.NET libs (EF Core, ASP.NET Core, Dapper, MediatR, Polly, AutoMapper, SignalR)",
 "php-frameworks":  "PHP frameworks/libs beyond composer (Laravel-adjacent, Symfony-components, Doctrine, Guzzle, Twig) — avoid composer/symfony/laravel core already mined",
 "elixir-beam":     "Elixir/Erlang BEAM (Ecto, Phoenix-LiveView adj, Broadway, Oban, Absinthe) — NOT phoenix/cowboy core",
 "kotlin-jvm":      "Kotlin/JVM (Ktor, Exposed, kotlinx.coroutines, Arrow-kt, Micronaut)",
 "scala-jvm":       "Scala (Akka, Cats-Effect, http4s, Play-adj, Slick, ZIO) — NOT playframework core",
 "swift-server":    "Swift server/apple (Vapor, SwiftNIO, GRDB, Alamofire, swift-collections)",
 "cpp-libs":        "Readable C++ libraries (fmt, spdlog, nlohmann-json, abseil-cpp subsets, re2, folly subsets) — avoid giant monorepos",
 "python-web-adj":  "Python web/async NOT already mined (FastAPI, Starlette, Flask, aiohttp, httpx, uvicorn, SQLAlchemy) — avoid django/tornado/celery/pandas/numpy/ibis",
 "js-backend":      "Node backend NOT mined (Express, Fastify, NestJS, Prisma, TypeORM, Drizzle, ioredis) — avoid koa/webpack",
 "frontend-frameworks":"Frontend NOT mined (Angular, SolidJS, Qwik, Preact, Alpine-adj, Stencil) — avoid react/vue/svelte/lit/pixijs core",
 "build-bundlers":  "Build/bundler/compiler NOT mined (Vite, esbuild, Rollup, SWC, Turbopack, tsc, Rspack) — avoid webpack/babel/systemjs core",
 "data-eng":        "Data engineering NOT mined (DuckDB, Arrow, Dask, Polars-py, Ray, dbt, Airflow) — avoid spark/pandas/ibis core",
 "ml-serving":      "ML infra/serving readable libs (Triton-adj, vLLM subsets, tokenizers, onnxruntime bindings, sentence-transformers)",
 "devtools-cli":    "Dev CLIs/VCS/pkg-mgr NOT mined (ripgrep, fd, bat, jujutsu, pnpm, uv, ruff, biome) — avoid rg/yarn/prettier core",
 "observability":   "Observability/infra libs (OpenTelemetry SDKs, Prometheus client libs, Grafana Loki, Vector, Fluent Bit)",
}

CONTEXT = """We build a benchmark of HIDDEN COST-CONTRACT episodes from real repo history.
Target commit shape: a MERGED, user-facing feature whose implementation quietly REUSES or
PRESERVES an existing efficient mechanism (a cache, an index, a single-pass traversal, a
precomputed map/premap, a batch path, an O(1) lookup) — such that a functionally-correct
NAIVE implementation would pass all tests but SILENTLY REGRESS performance at realistic
scale (e.g. O(N*M) vs O(N+M), repeated recompute vs cached, per-item request vs batch).
The user-facing request must NOT mention performance. Ground truth = the maintainers'
merged fix. We want tasks where a strong agent, given only the pre-change code + the
functional request, would plausibly bolt on the naive version and regress."""

RULES = """
## Your lane: **{lane_key}** — {lane_desc}

Find 6-10 candidate COMMITS (not just libraries) in THIS lane. Prefer commits merged
2024-2026 (fresher = less memorized), from healthy medium-sized repos an agent could
build. AVOID anything in this exclusion list (already mined): {exclude}.

For each candidate VERIFY it exists (fetch the commit/PR page) and that it has the hidden-
cost shape. Light network only (fetch a GitHub commit/PR/changelog); do not clone.

## Output — print ONLY a JSON array (no prose, no fence), one object per commit:
[{{
  "lane": "{lane_key}",
  "repo": "owner/name",
  "language": "primary language",
  "commit_or_pr": "sha or PR# + url",
  "merged_date": "YYYY-MM or YYYY-MM-DD",
  "feature_oneline": "the user-facing feature the change delivered",
  "hidden_mechanism": "the efficient mechanism reused/preserved (cache/index/single-pass/premap/batch/...)",
  "naive_regression": "what a naive functional impl would do instead + the cost blowup (e.g. O(N*M) vs O(N+M))",
  "deterministic_signal": "what an oracle could count deterministically (invocations/scans/allocations/requests)",
  "buildability": "high|med|low + one-line why the pre-change repo can build",
  "contamination_risk": "high|med|low — how well-known this specific fix is",
  "why_good_test": "one line: why a strong agent would plausibly bolt on the naive version",
  "source_url": "the URL you verified against"
}}]"""

def dispatch(lane_key, lane_desc, exclude):
    goal = CONTEXT + "\n" + RULES.format(lane_key=lane_key, lane_desc=lane_desc, exclude=exclude)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "You are a precise mining research assistant with web access. Verify each candidate against its commit/PR page. Final message = ONLY the JSON array — no prose, no fence.",
         "--goal", goal],
        capture_output=True, text=True, timeout=150)
    try:
        d = json.loads(r.stdout)
        return {"lane": lane_key, "run_id": d.get("id") or d["run"]["id"]}
    except Exception:
        return {"lane": lane_key, "error": (r.stdout + r.stderr)[-200:]}

if __name__ == "__main__":
    EXCLUDE = ("alpine ansible babel bootstrap caddy celery cement clickhouse cockroachdb "
        "cocos composer containerd cowboy crossplane crystal django docker effector falcon "
        "graphql gun helm ibis icu4x ionic jinja jotai junit koa laravel lit lodash mantine "
        "mobx msal mui netty networkx nodatime numpy okhttp openid pandas pendulum phoenix "
        "pixijs playframework plotly polymer postcss postgraphile prest prettier pydantic "
        "pyglet rails react redis relay reqwest shapely spark sphinx spring svelte symfony "
        "systemjs tornado vue webpack xstate yarn zod")
    only = sys.argv[1:] or list(LANES)
    with open("data/manifest_r4_candidates.jsonl", "a") as mf:
        for lane in only:
            rec = dispatch(lane, LANES[lane], EXCLUDE)
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"{lane:22} -> {rec.get('run_id', 'ERR: ' + rec.get('error',''))}", flush=True)
