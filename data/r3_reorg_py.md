# R3 flat-package -> Harbor 2.0 reorg (batch: ansible/falcon/compose/caddy)

Date: 2026-07-25. Source dir: `tasks_r3_fixed/` (in place). Exemplar: `tasks/perfprep-shapely-split-endpoint`.

## What was done per task

Layout for all four: `environment/{Dockerfile,setup.sh}`, `tests/{test.sh,oracle.*}`, `solution/{solve.sh,reference_careful.*}`, `instruction.md`, `task.toml`, references + validation reports kept at top level. All repaired oracles moved byte-identical (falcon verified against `checksums.json`; others moved with `mv`, untouched). task.toml copied from exemplar schema: same artifacts excludes, `[agent]` 1800s allowlist with exemplar `allowed_hosts`, `[verifier]` 600s no-network, `[environment]` public, build_timeout 1800, `nodus/` name prefix, metadata explanations derived from each validation report.

### perfprep-ansible-mount-facts-dedup (python)
- Base `python:3.11-bookworm` (+git, patch); setup.sh clones ansible @2a6fd25, strips `.git`, builds `.venv` (py3.11), installs editable + pytest. Repo at `/workspace/ansible`.
- test.sh: venv python runs `tests/oracle.py /workspace/ansible`, greps `PASS(efficient)` (oracle prints JSON verdict), writes reward.txt + `reward=X exit=N` stderr line.
- solve.sh: runs `reference_careful.py <repo>` (self-contained: pipes embedded zlib patch into `patch -p1`). Resources: cpus 1 / 1024 MB / 10240 MB (exemplar defaults).

### perfprep-falcon-lazy-media (python, was `__`-flattened)
- Restored subpaths per `final.json` manifest: `environment__Dockerfile` -> `environment/Dockerfile` (python:3.6.15-bullseye, runs setup.sh at build, WORKDIR /app/falcon), `tests__oracle.py` -> `tests/oracle.py`, `solution__reference_careful.sh` -> `solution/reference_careful.sh`. Newer-mtime top-level `setup.sh` chosen over stale `environment__setup.sh` (diff only: `${FALCON_REPO:-}` param + `${HOME}` vs `/root`); `oracle.py`==`tests__oracle.py` (identical). Deleted flattened copies + stale `.pyc`.
- New exemplar-style test.sh replaces old `/tests`-hardcoded `tests__test.sh` (adds `reward=X` contract); `tests/oracle.sh` launcher kept byte-identical. solve.sh runs sibling `reference_careful.sh`. Resources: 1 / 1024 / 10240.

### perfprep-docker-compose-prestart (Go)
- Base `golang:1.25-bookworm`; setup.sh (unmodified) installs pinned go1.25.9 over base, clones compose @943f8c9, `make build`, strips `.git`. Repo `/workspace/compose`.
- tests/oracle.sh kept byte-identical (self-injects gzip/base64 Go oracle test, writes its own reward, prints `PASS(efficient)`/`FAIL(...)`); test.sh wraps with 580s timeout + reward contract. solve.sh cds into repo (reference script pipes patch to `git apply` in cwd). Resources: cpus 2 / 4096 MB / 12288 MB storage (compose module cache is large).

### perfprep-caddy-prefer-wildcard (Go)
- Base `golang:1.23-bookworm` + python3/patch via apt (buildpack-deps scm variant lacks python3, needed by oracle.py; setup.sh sees go1.23 and skips its amd64-only tarball install, so arm64 builds also work). Repo at `/app` (APP_DIR default); caddy prebuilt in setup.
- test.sh: `python3 tests/oracle.py /app` (oracle builds candidate itself via `go build`, prints `VERDICT:` line, writes own reward) + wrapper reward contract. solve.sh: `git apply` reference_careful.patch with `patch -p1` fallback. Resources: 2 / 4096 / 10240.

## Validation
- `tomllib` parse: 4/4 OK. `bash -n`: all 18 shell scripts OK. `py_compile`: all 6 python files OK.
- Falcon sha256 vs repaired `checksums.json`: oracle.py, oracle.sh, setup.sh, instruction.md, both patches — all MATCH.
- Exec bits set on all test.sh / solve.sh / setup.sh / reference *.sh.

## Notes / risks
- Verifier 600s per exemplar directive is tighter than the tasks' original settings (caddy 900, compose 1200); inner `timeout 580` for Go oracles. If cold `go build` of a heavily-modified candidate exceeds this, bump `[verifier] timeout_sec` + inner timeout.
- Docker builds not executed here (no image pull/run in this pass); layout + syntax validation only.
