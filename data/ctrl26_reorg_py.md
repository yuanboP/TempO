# ctrl26 Harbor 2.0 reorg — python/systems batch (6 tasks)

Date: 2026-07-24. Converted in place under `tasks_ctrl26/`, mirroring the exemplar
`tasks/perfprep-shapely-split-endpoint/` (schema_version 1.3, artifacts block, allowlist
agent network with LLM endpoints, no-network verifier, exemplar test.sh reward contract).

## Per-task layout (all 6)
- `environment/Dockerfile` + `environment/setup.sh` (moved from top level; run at BUILD time:
  clone before_sha, strip .git, install deps — agent starts in a ready workspace).
- `tests/test.sh` + `tests/oracle.py` (oracle moved, byte-identical; test.sh writes
  `/logs/verifier/reward.txt`, greps `PASS(efficient)`, prints `reward=X exit=N` to stderr, exits 0).
- `solution/solve.sh` + copy of `reference_careful.*` (originals kept at top level, as are
  `reference_naive.*` and `package.json` manifests).
- `task.toml` rewritten: name `nodus/<dirname>`, exemplar artifacts + allowed_hosts verbatim,
  agent timeout 1800 / verifier 600 no-network / environment public.

## Per-task specifics
| task | base image | workdir | cpus/mem | notes |
|---|---|---|---|---|
| perfprep-celery-chord-chain-c26 | python:3.12-bookworm | /workspace/celery | 1 / 2048 | venv at /workspace/.venv; solve.sh runs reference_careful.sh (in-place edit of canvas.py, editable install) |
| perfprep-cement-lazydeps-c26 | python:3.12-bookworm | /app | 1 / 2048 | system-python `pip -e .[cli]`; Dockerfile adds `pip install pyyaml` (oracle imports yaml — env plumbing only); test.sh exports CEMENT_REPO=/app |
| perfprep-cement-logfile-c26 | python:3.12-bookworm | /workspace/cement | 1 / 2048 | setup.sh called with explicit /workspace/cement arg; venv at repo/.venv; oracle takes repo as argv[1] |
| perfprep-ibis-databricks-volume-c26 | python:3.12-bookworm | /app/ibis | 2 / 4096 | uv sync --extra databricks at build; oracle self-execs into /app/ibis/.venv; build_timeout 1800 (kept original — heavy dep sync) |
| perfprep-redis-sdiffcard-c26 | debian:12-slim | /app/redis | 2 / 4096 | C build (make redis-server/redis-cli) at image build; oracle rebuilds itself before verifying, so solve.sh only applies patch; test.sh inner timeout 540 (rebuild + 300k-key benchmark); build_timeout 1800 |
| perfprep-shapely-empty-distance-c26 | python:3.12-bookworm | /app/shapely | 2 / 4096 | GEOS 8f2364fc built from source to /opt/geos at image build; Dockerfile ENV GEOS_CONFIG/LD_LIBRARY_PATH; solve.sh applies patch then `setup.py build_ext --inplace` (no network needed); build_timeout 1800; storage 12288 |

## Deviations from the brief (flagged)
- build_timeout_sec: 900 for the three light tasks; kept the original 1800 for ibis/redis/shapely
  (GEOS-from-source, full redis make, uv sync realistically exceed 900 s on 2 cpus; exemplar itself uses 1200).
- redis test.sh uses inner timeout 540 (vs 480 elsewhere) because the oracle re-runs make before benchmarking.

## Validation
All 6: `tomllib.load(task.toml)` OK; `bash -n` on setup.sh/test.sh/solve.sh (+ celery reference_careful.sh) OK;
`py_compile` of each tests/oracle.py OK; oracles moved untouched (judgment logic byte-identical);
`__pycache__` build junk removed; test.sh/solve.sh/setup.sh chmod +x.

Not yet done: no docker build / end-to-end harbor run was executed (validation was static only).
