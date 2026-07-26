# R3 heavy-build tasks: Harbor 2.0 reorg (2026-07-25)

Converted 4 flat packages in `tasks_r3_fixed/` in place to the Harbor layout
(`environment/` + `tests/` + `solution/` + rewritten `task.toml`), schema copied
from the `tasks/perfprep-okhttp-alpn` / `perfprep-shapely-split-endpoint`
exemplars: schema_version 1.3, artifacts block, `[task] name = "nodus/..."`,
`[agent] timeout_sec=1800 network_mode=allowlist` with the exemplar's exact
`allowed_hosts`, `[verifier] timeout_sec=600 no-network`, `[environment]
network_mode=public, os=linux, build_timeout_sec=1800`. Oracles moved with `mv`
(byte-identical, repaired Jul-25 versions). Validation: all 4 task.toml parse
with tomllib; every *.sh passes `bash -n`; helm oracle.py py_compiles; exec
bits set. No `__`-flattened paths existed in these 4.

## Per task

### perfprep-containerd-conditional-gc (Go, repo at /workspace/containerd)
- New environment/Dockerfile: debian:12-slim + ca-certs/curl/git/patch; setup.sh
  (unchanged) installs Go 1.26.2 + build deps, clones pinned SHA, strips .git,
  `go mod download`, runs metadata tests, `make binaries`.
- tests/test.sh: evidence-mode wrapper (reward 0.0/1.0 on `PASS(efficient)`,
  inner `timeout 540`, always exit 0). Oracle also writes reward.txt itself;
  values agree.
- solution/solve.sh: `patch -p1 < reference_careful.patch` in repo root.
- Resources: cpus 2, memory 4096, storage 20480.
- Docker-in-docker check: NOT needed. The oracle injects a Go test into
  core/metadata and exercises Bolt-DB GC via `go test` only — no containerd
  daemon, no dockerd. `make binaries` at image build is plain compilation.
  No smoke risk from daemon requirements.

### perfprep-helm-dependency-lint (Go, repo at /app)
- Was already partially Harbor-shaped. Kept existing environment/
  (golang:1.22.12-bookworm Dockerfile + setup.sh, identical to flat copies).
- Duplicate resolution: top-level oracle.py (mtime Jul 25 13:27, repaired —
  adds VerdictEmitted wrapper so unexpected exceptions become
  FAIL(verifier-error)) replaced the stale tests/oracle.py (Jul 24).
  setup.sh / reference_careful.sh flat copies were byte-identical to subdir
  copies and were removed; reference_naive.sh moved into solution/.
- tests/test.sh rewritten from bare `python3 /tests/oracle.py` (no reward line)
  to the exemplar reward-emitting wrapper (`HELM_REPO=/app`).
- solution/solve.sh: cd /app then run reference_careful.sh (it writes files
  relative to cwd).
- Resources: cpus 2, memory 4096, storage 12288.

### perfprep-spring-httpheaders (JVM/Gradle, repo at /app)
- New environment/Dockerfile: eclipse-temurin:17-jdk-jammy + git/python3/patch;
  setup.sh (unchanged) clones pinned SHA, strips .git, warms Gradle cache via
  `:spring-web:test` + `:spring-web:jmhJar`.
- tests/test.sh: exemplar wrapper, `REPO_DIR=/app`, greps `PASS(efficient)`.
- solution/solve.sh: `patch -p1` (patch has `--- a/ +++ b/` headers, no
  diff --git line; patch -p1 handles it).
- Resources: cpus 2, memory 6144, storage 30720.

### perfprep-playframework-assets-encodings (JVM/sbt 0.13, repo at /workspace/playframework)
- New environment/Dockerfile: eclipse-temurin:8-jdk; setup.sh (unchanged)
  installs sbt-launch 0.13.13, clones pinned SHA, `sbt 'project Play' compile
  test:compile` to warm the Ivy cache, strips .git. WORKDIR
  /workspace/playframework (replaces old toml `workdir` key, which the
  exemplar schema does not carry).
- tests/test.sh: exemplar wrapper, `PLAY_REPO=/workspace/playframework`, greps
  `PASS(efficient)` (oracle prints `VERDICT PASS(efficient)`).
- solution/solve.sh: `patch -p1` with a/framework/... paths from repo root.
- Resources: cpus 2, memory 6144 (sbt JAVA_OPTS uses -Xmx3G), storage 20480.

## Risks / notes
- Verifier timeout tightened to the mandated 600s (inner `timeout 540`). The
  original flat tomls allowed 900-3600s for these verifiers; the Spring oracle
  (gradlew test + jmhJar + JMH run) and Play oracle (sbt test compile + run)
  are the ones most likely to brush against 600s on slow hosts. If smoke runs
  show timeouts, the fix is raising [verifier] timeout_sec, not the oracles.
- Verifier is no-network; Gradle/sbt/go caches are warmed at image build as
  root, so offline re-runs should resolve from cache. Any dynamic-version
  resolution attempt at verify time would surface as FAIL(verifier-error) /
  performance-unavailable, not a hang.
- Agent network went from no-network (flat tomls) to the mandated exemplar
  allowlist (LLM endpoints only) — no code-hosting hosts, so no upstream-fix
  contamination vector via curl.
