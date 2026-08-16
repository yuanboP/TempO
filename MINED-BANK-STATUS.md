# The mined half: real open-source repositories, standardised into tasks

The bank has two halves that defend different threats and are never pooled. This is
the mined one: every task is a real commit in a real repository, so an efficient
solution provably existed and professionals chose it. The risk it carries is
memorisation, which is what the self-constructed half (`tasks_synth/`) exists to
cover.

Target for this half: 50 tasks that pass every gate.

## What is actually on disk, 2026-08-15

| bank | tasks | what it is | verified how far |
|------|-------|-----------|------------------|
| `tasks/` | 185 | the historical pool, including the 17 the paper scores | the 17 are fully scored |
| `tasks_r4_final/` | **43** | the R4 mining round | 11 shown discriminative against a model (`data/r4_discriminative.json`) |
| `tasks_r5/` | 25 | the R5 mining round | built and self-validated by the build agent; independent calibration **running now** |
| `tasks_r3_fixed/` | 16 | R3, graduated | four gates passed, smoke 15/15 |
| `tasks_ctrl26/` | 11 | post-cutoff control group (>2026-02-16) | 11/11 dual-reference validated |

`R4-STATUS.md` says "50/50 tasks in tasks_r4_final". There are 43. That document is
from 2026-07-26 and has not tracked the directory since; treat this file as the
count of record.

## Language spread, read from the toolchain each setup.sh installs

Reading the Dockerfile's base image is misleading here -- most tasks start from
`python:3.12-bookworm` and then install the real toolchain, clone the repository at
the pre-change parent commit, and build it. `perfprep-actix-web-named-url-params` is
`FROM python` and runs `rustup` + `cargo check` on actix-web.

| bank | languages |
|------|-----------|
| r4_final (43) | go 10, python 7, elixir 5, c++ 5, javascript 4, rust 3, java 2, php 2, swift 1, ruby 1, c# 1 |
| r5 (25) | python 6, go 5, rust 4, ruby 2, java 2, elixir 2, c++ 1, javascript 1, swift 1 |
| r3_fixed (16) | javascript 6, go 4, python 2, java 2, c++ 1 |
| ctrl26 (11) | python 3, javascript 3, c++ 3, java 1 |

That is 13 languages across the mined half, which is the property the synthetic half
cannot supply: those are two languages by construction.

## The gate that decides the count

A mined task counts toward 50 when its two references land on opposite verdicts on
Modal -- careful → PASS(efficient), naive → FAIL(regressed) -- run independently of
the agent that built it. Build-agent self-validation does not count; the R1-R3
rounds taught that.

Right now that is: 17 scored + 11 R4-discriminative + 16 R3 = 44 with independent
evidence, and 25 R5 + 32 R4 awaiting it. The R5 calibration is running
(`jobs/r5-cal-2`, 50 variants, 25 tasks).

## Known blockers

* **32 of the 43 R4 tasks have no independent calibration.** The July run was capped
  by Modal concurrency (~1 sandbox/min) and heavy-language build timeouts, not by
  task defects -- but until it is run, they are unverified.
* **Two R5 candidates never built**: biomejs/biome and spring-projects/spring-boot.
  Re-dispatched 2026-08-15; both timed out again.
* **The R5 recovery fixes** (`data/r5_recovery.json`, 12 items) have replacement code
  produced but not landed.
