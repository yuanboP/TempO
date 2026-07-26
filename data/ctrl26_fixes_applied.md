# ctrl26 reviewer fixes applied (2026-07-24)

Source: `data/ctrl26_review.json` (8 FIX verdicts). KEEP packages
(`perfprep-okhttp-header-limits-c26`, `perfprep-shapely-empty-distance-c26`,
`perfprep-vue-interop-slots-c26`) untouched. All edited files re-checked:
`python3 -m py_compile` (4 oracles), `bash -n` (svelte oracle.sh), `node --check`
(pixijs oracle.mjs), `tomllib` parse (2 task.toml).

## 1. perfprep-celery-chord-chain-c26 — FAIL(regressed) conflation
- `oracle.py` line 87: perf-workload `except` handler changed from
  `fail("regressed", ...)` to `fail("correctness", ...)`. `FAIL(regressed)` now
  only emitted on the `serialized_bytes > MAX_SERIALIZED_BYTES` branch.

## 2. perfprep-cement-lazydeps-c26 — network_mode + prompt-text pin + __pycache__
- `task.toml`: added `network_mode = "no-network"` under `[verifier]`.
- `oracle.py`: removed the literal `PROMPT_MARKER = "Enable Feature:"` text pin.
  Prompts are now counted structurally (review option "count prompts
  structurally (e.g. any interactive read)"): a `sitecustomize.py` shim is
  injected via `PYTHONPATH` into the `cement generate` subprocess; it wraps
  `builtins.input` and writes the interactive-read count to
  `ORACLE_PROMPT_COUNT_FILE` at exit. Any equivalent prompt phrasing is counted
  identically; prompt text is no longer graded verbatim. Mechanism sanity-tested
  standalone (2 input() calls -> count=2; 0 calls -> count=0).
- `oracle.py`: relaxed exact equality per review's optional note:
  `efficient = blocked_prompts == 1 and dag_prompts == len(dag)` ->
  `blocked_prompts <= 1 and dag_prompts <= len(dag)`.
- Deleted stray `__pycache__/` directory from the package.

## 3. perfprep-cement-logfile-c26 — FAIL(regressed) conflation
- `oracle.py` (~line 182): `measure_amplification` exception path relabeled from
  `FAIL(regressed)` to `FAIL(correctness)` (review allowed correctness or
  verifier-error; correctness chosen for consistency with celery — the crash
  occurs while exercising agent code). `FAIL(regressed)` now only emitted when
  `amplification > MAX_AMPLIFICATION`.

## 4. perfprep-ibis-databricks-volume-c26 — over-pinned call counts
- `oracle.py` `check_correctness`:
  - `create_calls != 1` -> fails only if `create_calls < 1` (i.e. `>= 1`
    accepted; idempotent per-registration CREATE VOLUME IF NOT EXISTS no longer
    killed; perf gate `setup_sql == 0` still enforces laziness).
  - `put_calls != 100` -> fails only if `put_calls > 100` (upper bound only).
  - PUT counting de-fragilized: replaced substring `"PUT "` (trailing-space
    fragile) with statements whose first token starts with `PUT`
    (`sql.upper().lstrip().startswith("PUT")`), per review's optional note.

## 5. perfprep-lodash-template-c26 — instruction/oracle mismatch
- `instruction.md`: appended the reviewer's exact sentence after the existing
  "rejected without executing any text" sentence: "Invalid own import names
  must cause `_.template` to throw an error before any text in the name is
  evaluated." No oracle change (per review).

## 6. perfprep-pixijs — missing config + manifest normalization
- `task.toml`: added `[task]` section with
  `name = "perfprep-pixijs-custom-batcher-limits-c26"` (review specifies the
  name matching result.json's `task_name`; note the dispatcher's instruction
  text said "nodus/perfprep-pixijs-cache-c26", which matches neither the review
  nor the manifest nor the task content — review value used).
- `task.toml`: added `network_mode = "no-network"` under `[verifier]`.
- Renamed stray `result.json` -> `package.json` (review: "remove or rename";
  sibling packages carry the identical manifest layout as `package.json`, so
  the rename both removes the stray file and normalizes the layout while
  preserving the validation data).

## 7. perfprep-redis-sdiffcard-c26 — FAIL(regressed) conflation
- `oracle.py` `main()`: the `performance(client)` exception handler now catches
  `AssertionError` separately -> `FAIL(correctness)` (functional wrong-answer
  at scale), and all other exceptions -> `FAIL(verifier-error)`
  (infrastructure). `FAIL(regressed)` reserved for `ratio < MIN_RATIO`.

## 8. perfprep-svelte-boundary-c26 — FAIL(regressed) conflation
- `oracle.sh` line 204: missing-metric branch (`PERF_METRIC_MS` unparseable)
  changed from `FAIL(regressed): performance metric missing` to
  `FAIL(verifier-error): performance metric missing`. `FAIL(regressed)` now
  only emitted when `median > 1200 ms`.
