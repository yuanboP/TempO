# R3 JS-branch Harbor 2.0 reorg (tasks_r3_fixed/)

2026-07-25. Converted 7 flat perfprep packages to runnable Harbor 2.0 layout in place, modeled on
`tasks/perfprep-lodash-by-iteratee/` (schema_version 1.3, artifacts excludes, agent 1800s allowlist
with exemplar hosts, verifier 600s no-network, environment public build 1800s).

Layout per task: `environment/{Dockerfile,setup.sh}`, `tests/{test.sh,oracle.*}` (repaired oracle copied,
logic untouched), `solution/{solve.sh,reference_careful.*}`, rewritten `task.toml`. Originals kept at top level.
test.sh contract: default reward 0.0, run oracle under `timeout 540`, grep `PASS(efficient)` -> 1.0,
emit `reward=X exit=N` to stderr, always exit 0.

| Task | Base image | Repo workdir | Oracle invocation | Solve | cpus/mem/storage |
|---|---|---|---|---|---|
| perfprep-babel-comments | node:16-bullseye | /app | `BABEL_REPO=/app node tests/oracle.js` (self-rebuilds parser) | git apply patch | 2/4096/12288 |
| perfprep-bootstrap-scrollspy | node:20-bookworm | /workspace/bootstrap | `node tests/oracle.js --repo /workspace/bootstrap` (self-runs js-compile; jsdom in .oracle-deps) | git apply patch | 2/4096/10240 |
| perfprep-koa-ipv6-url | node:20-bookworm | /workspace/koa | `node tests/oracle.js /workspace/koa`; test.sh prepends /workspace/.tools node-v8.17.0 to PATH | git apply patch | 1/2048/4096 |
| perfprep-polymer-after-first-render | node:4.9.1 | /app | `node tests/oracle.js /app` (reads built dist, no rebuild) | git apply patch + `gulp` rebuild of dist | 2/4096/8192 |
| perfprep-yarn-dedupe | node:12.22.12-bullseye | /workspace/berry | `bash tests/oracle.sh /workspace/berry` (embedded py oracle; Dockerfile ensures python3+xz) | run reference_careful.sh (embedded git-apply) | 2/4096/20480 |
| perfprep-alpine-resize | node:20-bookworm | /app | `ALPINE_REPO=/app node tests/oracle.js` (self-builds, self-forks cases) | `ALPINE_REPO=/app bash reference_careful.sh` (oracle rebuilds) | 2/4096/12288 |
| perfprep-alpine-morph-between | node:20-bookworm (restored Dockerfile) | /app | `node tests/oracle.js /app` | git apply patch + `npm run build` | 2/4096/8192 |

Package-specific notes:
- alpine-morph-between: restored flattened `environment__*` -> environment/, `references__*` -> references/;
  discarded stale `tests__oracle.js` (10:55, 9212 B) in favor of repaired top-level `oracle.js` (13:26, 10601 B);
  replaced flat test.sh/solve.sh with exemplar-contract versions (solve keeps its git apply + npm run build).
- Base images follow setup.sh needs, not a blanket node 20/22: polymer setup hard-fails unless node 4.x
  (old toml pinned node:4.9.1); babel pinned node:16; yarn berry pinned node:12.22.12. Others node:20-bookworm.
- Verdict strings verified per oracle: babel/polymer `PASS(efficient)`, bootstrap `PASS(efficient)`,
  koa `VERDICT PASS(efficient)`, resize `PASS(efficient)`, yarn (py) `PASS(efficient)`, morph JSON
  `{"verdict":"PASS(efficient)"}` — all matched by the fixed grep.
- Oracle logic untouched everywhere; only copied newest (repaired) versions into tests/.
- Uniform toml overrides old per-package settings (e.g. yarn's former agent 7200s / verifier 1800s / 4 cpu / 8 GB
  now 1800/600/2/4096 per directive). Risk: yarn oracle rebuilds the CLI inside the verifier (py timeout 1500s)
  — may be tight under the 540s test.sh timeout on slow builders; flag if timeouts appear in runs.
- polymer node:4.9.1 build reaches github + bower over old TLS stack; verify environment build in CI before batch runs.

Validation: tomllib parse OK x7 (schema/agent/verifier fields asserted), `bash -n` OK on all *.sh,
`node --check` OK on all tests/oracle.js. Not build-tested (no docker run in this pass).
