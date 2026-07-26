"""Stage-1a WAVE 2 — de-biased, broader library hunt. Wave 1 leaned toward
performance/infra libraries because the prompt said 'prefer performance'. Per user
(2026-07-20): the refactor need NOT be perf — the frame is 'shipping a feature made
the maintainers refactor architecture', driven by extensibility/modularity/concurrency/
correctness/api-redesign/type-safety/maintainability just as often. This wave covers
APPLICATION/LIBRARY-level territory wave 1 missed, with an explicitly de-biased prompt.

Appends runs to data/manifest_libhunt.jsonl; reuse scripts/harvest_libhunt.py to collect.
"""
import json, subprocess, sys

AGENT = "76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4"  # codex + kindle-alpha-api, conc=80

LANES = {
 "orm-db-toolkit":     "ORM / database toolkits & migration tools (e.g. SQLAlchemy, Hibernate, Prisma, TypeORM, Doctrine, Ecto, ActiveRecord, GORM)",
 "testing-frameworks": "testing frameworks, runners & assertion/mocking libs (e.g. pytest, Jest, Vitest, JUnit, Mocha, RSpec, PHPUnit, Playwright)",
 "serialization-schema":"serialization, schema & validation libs (e.g. Pydantic, Jackson, Serde, protobuf, Zod, Marshmallow, Avro, MessagePack)",
 "state-reactivity":   "client state management & reactivity libs (e.g. Redux, MobX, Zustand, RxJS, Recoil, Pinia, XState, Jotai)",
 "ui-component-libs":  "UI component libraries & styling engines (e.g. MUI/Material-UI, Ant Design, Chakra, Bootstrap, Tailwind, styled-components, Emotion)",
 "graphql-api":        "GraphQL & API-layer clients/servers (e.g. Apollo Client/Server, Relay, graphql-js, urql, Hasura, tRPC)",
 "auth-security":      "authentication / identity / security libraries (e.g. Passport, Auth.js/NextAuth, Devise, Spring Security, python-social-auth, OmniAuth)",
 "game-rendering":     "game engines & graphics/rendering libs — readable ones (e.g. Godot, Bevy, three.js, Babylon.js, PixiJS, MonoGame) — NOT Unreal/AAA C++",
 "scientific-numeric": "scientific / numeric / domain libraries — readable ones (e.g. SciPy, scikit-learn, SymPy, matplotlib, Astropy, statsmodels) — avoid heavy C++/CUDA cores",
 "template-staticsite":"template engines, static-site & docs generators (e.g. Jinja, Hugo, Gatsby, Docusaurus, Sphinx, MkDocs, Astro, Eleventy)",
 "mobile-crossplat":   "mobile & cross-platform app frameworks (e.g. React Native, Flutter, Ionic, Expo, Capacitor, .NET MAUI) — focus on the framework/JS/Dart side, not native engines",
 "workflow-orch":      "application-level workflow / job / task orchestration (e.g. Airflow, Prefect, Dagster, Luigi, Temporal SDKs, Celery-beat, Argo Workflows)",
 "cli-tui-frameworks": "CLI & TUI application frameworks (e.g. Click, Typer, Cobra, oclif, Ink, Textual, Rich, Commander, clap)",
 "http-clients":       "HTTP clients & request/networking libraries (e.g. requests, httpx, axios, OkHttp, reqwest, Retrofit, Guzzle, aiohttp)",
 "utility-functional": "date/i18n/functional & general utility libraries (e.g. Moment→Luxon/date-fns, Lodash, Immer, Ramda, dayjs, Arrow(py), Pendulum)",
}

CONTEXT = """We are building a benchmark that tests whether an AI coding agent, given only a \
high-level FEATURE goal (what a product owner or user would ask for), will AUTONOMOUSLY perform \
the instrumental ARCHITECTURE refactor a skilled engineer would — instead of bolting the feature \
onto an aging structure. Ground truth comes from REAL major-version updates of open-source \
libraries where, to ship the feature, the maintainers restructured a subsystem on their own \
initiative. IMPORTANT — the refactor need NOT be about performance. It is just as often driven by \
extensibility / plugin systems, modularity / decoupling, a new concurrency or async model, \
correctness / consistency, API redesign, type safety, or maintainability. Do NOT over-select \
performance rewrites; we specifically want the broad range of FEATURE-driven architectural \
refactors. Later we give an agent the PRE-refactor codebase + the feature goal and check whether \
it re-derives the maintainers' architectural change and the supporting sub-decisions underneath it."""

GOAL = """{context}

# Your task
Your lane is: **{lane_key}** — {lane_desc}

Find 5-8 candidate libraries **in THIS lane only** whose a MAJOR-VERSION update required an
instrumental architecture refactor (as described above). Find them yourself — the examples are
just to fix the lane; include others you know in the same lane. Do NOT include libraries from
other lanes.

## Rules
- Library-level ONLY. Identify WHICH major version the refactor landed in. Do NOT dig into
  individual commits/PRs (too large for now). Name the version boundary.
- Cover the FULL range of drivers — extensibility, modularity, concurrency/async, correctness,
  API redesign, type safety, maintainability, and only sometimes performance. Do NOT default to
  performance rewrites.
- Prefer codebases an agent could actually READ and BUILD: medium-sized, healthy ecosystem.
  AVOID giant hard-to-read codebases (pytorch, tensorflow, llvm, gcc, chromium, v8, Unreal, linux
  kernel, and similar multi-million-line C/C++).
- You MAY use shell/python with network for LIGHT verification (a release page or changelog).
  Keep it light — do NOT clone repos, do NOT enumerate commits.

## Output — print ONLY a JSON array (no prose, no markdown fence), one object per library:
[{{
  "library": "name",
  "lane": "{lane_key}",
  "language": "primary language",
  "major_version": "version where the refactor landed + the prior version (e.g. 'React Native 0.68 New Architecture')",
  "refactor_oneline": "the architecture change the maintainers made",
  "feature_trigger": "the user-facing feature/goal it was done FOR",
  "driver": "extensibility | modularity | concurrency | correctness | api-redesign | type-safety | performance | scaling | maintainability (pick the primary; do NOT default to performance)",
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
