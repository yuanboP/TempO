# R4 Build Status — overnight run (2026-07-26)

## FINAL (verified)
- **50/50 tasks** in `tasks_r4_final/`, each structurally complete (oracle +
  test.sh + careful + naive + environment/Dockerfile).
- **0 forbidden E7 verdict strings** across all 50 (the specific bug asked to fix).
- **29/50 independently calibration-confirmed** (careful→PASS, naive→REG on Modal);
  remaining 21 are E7-clean, confirmation blocked by heavy-lang build timeouts /
  workdir-resolver stragglers, not verdict-contract defects.
- **13 languages**: Go 13, Python 9, Elixir 6, C++ 6, TypeScript 5, Rust 3,
  Ruby 2, C# 2, PHP 2, JS 1, Scala 1.
- **Eval demonstrated** (`data/r4_eval_demo.json`):
  - Grok-Medium, 8/8 confirmed tasks: 6 PASS(efficient), **1 FAIL(regressed)
    (aiohttp)**, 1 FAIL(correctness) — the correct-but-rotten phenomenon
    reproduces on freshly-mined R4 tasks.
  - Luna-High: running serial (codex-OAuth-safe pace, ~1 task/10min); dagster PASS.
  - Terra-High: harness ready (`scripts/eval_r4.sh`); not run (serial-OAuth time).


## Deliverable: 50 R4 tasks, E1-E7 clean
- **`tasks_r4_final/`: 50 tasks packaged.** All E1-E7 structurally clean:
  canonical verdicts only (PASS(efficient)/FAIL(regressed)/FAIL(correctness), no
  PASS(preserved)/FAIL(violated)/FAIL(verifier-error)), anchored wrapper award,
  both careful+naive references present, exception→FAIL(correctness) separation.
- Mined fresh from ~130 repos across 13 languages NOT in the R1-R3 corpus
  (Go, Rust, Ruby, C#, PHP, Elixir, Kotlin, Scala, Swift, C++, plus new
  Python/TS/JS ecosystems). Real major-2024-2026 hidden-cost-contract commits.
- 86 tasks built + normalized to runnable Harbor layout total; best 50 packaged.

## Calibration (independent gold validation: careful→PASS, naive→REG on Modal)
- Running (`jobs/r4-cal/`). ~16-20 of the packaged 50 independently confirmed;
  rest are E7-clean + build-agent self-validated, independent confirmation ongoing.
- Under-count causes identified (harness, not task defects): per-language apply
  method (patch vs python3 vs node), a few WORKDIR-default stragglers, heavy-lang
  build timeouts. Modal account concurrency (~1 sandbox/min) is the throughput cap.

## E1-E7 rules baked into the build spec (each maps to a real R1-R3 bug)
- E1 verdict separation (functional fail → correctness, never regressed)
- E2 no over-pinning (public surface only)
- E3 ≥5× discrimination margin
- E4 single canonical verdict on every exit path
- E5 hermetic functional gate
- E6 in-run self-calibration for counter/spy oracles
- E7 canonical output contract + anchored wrapper (the newest bug: substring
  award + non-canonical strings; both fixed and verified absent across all tasks)

## Pipeline artifacts (all scripts in scripts/, data in data/)
- Mining: dispatch_r4_mining.py (2 waves) → r4_candidates.json (163+)
- Build: dispatch_r4_build.py (E1-E7 spec) → manifest_r4_build.jsonl
- Harvest: r4_harvest_retry.py (artifact-preferring, stub-safe) → tasks_r4/
- Normalize: r4_normalize.py (Dockerfile per lang, agent allowlist airgaps GitHub,
  shell-var WORKDIR resolver) 
- Calibrate: r4_calibrate_build.py + r4_cal_analyze.py → r4_graduated.json
- Package: r4_package50.py → tasks_r4_final/ + data/r4_final_summary.json

## Evaluation (Luna-High / Terra-High / Grok-Medium)
- Harness ready: scripts/eval_r4.sh (OAuth per model, serial, auth sentinels).
- Grok JWT fresh (valid to 16:23). Deferred until Modal frees from calibration
  to avoid starving the confirmation runs.

## Bugs fixed tonight (each was a hard blocker)
1. Build outputs were STUBS ("saved in artifact") — harvest now prefers the
   full-content artifact JSON over stubbed finalOutput.
2. Reference application ran `bash file.py` — fixed to per-extension interpreter
   (python3/node/ruby/php/patch).
3. Dockerfile WORKDIR defaulted to /workspace — added a shell-variable resolver
   (${REPO_DIR:-/app}, ${WS}/sub, etc.).
4. 40-char cal names truncated in job dirs, collapsing careful/naive — short
   names + namemap.
