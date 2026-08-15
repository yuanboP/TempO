# tasks_synth_gap — the 24 Nodus-authored tasks between the core 24 and the target 50

Dispatched by `scripts/dispatch_synth_gap.py`, which briefs the build agents on the
recipe the core bank cost five rewrites to learn. The first 24 were dispatched
without that brief and every one came back at 0 % rot, so the brief is the point.

## Where they stand

| gate | result |
|------|--------|
| runs completed | 24/26 (event-subscriber-index and depgraph-order-cache timed out) |
| generators import | 24/24 |
| **discriminate** (careful → PASS, naive → FAIL(regressed)) | **24/24** |
| repository self-tests pass as shipped | 24/24 |
| static audit (layout, verdict contract, reward path, leaks) | 24/24 clean |
| **cost is real (wall clock)** | **not established** |
| evaluated against a model | not yet |

## What the gates caught

**Ten references were Python written into `.mjs` files.** Five TypeScript tasks had
build agents patch a JavaScript repository with a Python script, which is fine --
a reference is a script that edits files, not part of the repo -- but `scaffold.verify`
picked its interpreter from the file extension and reported APPLY-FAILED. It now
tries the repository's interpreter and falls back to the other. That took the batch
from 19/24 to 24/24 discriminating.

**Four "oracle never emits FAIL(correctness)" reports were my audit's fault.** Those
oracles write `fail("correctness", ...)` and interpolate, so a literal search for the
string missed a path that is plainly there. The check now accepts either form.

**Seven "instruction leaks the mechanism: index" reports were also false.** The word
appears as `src/index.mjs`, as an array position, and as the domain vocabulary of a
search library. The rule now only fires on the mechanism sense -- "builds an index",
"maintains an index".

**One real leak**, in socket-pool-reuse: the instruction opened "Add a warm-up to the
cache client". Reworded.

## What is not established

The core bank's lesson was that discrimination is not enough: three of those tasks
count 93×, 291× and 525× more operations and take 1.2× the time, because the counted
operation is cheap in the shipped artifact. That check has **not** been done here.

A subprocess-level screen was attempted and is not usable: after subtracting the
interpreter floor, half these tasks show a careful time at or below the measurement
resolution, and a ratio of 1.00× is then noise rather than a finding. Settling it
needs a per-task in-process harness like `scripts/synth/wallclock2.py`, which is real
work and has not been done.

Two signals worth keeping from that screen, because they are large enough to survive
the noise: index-commit-batch (375×) and audit-append-batch (15×) look genuinely
expensive, and mesh-normal-precompute at 0.09× looks inverted -- the naive reference
appearing *faster* than the careful one, which if it holds up means that task is
measuring the wrong direction.

## Reproducing

```
python3 /tmp/gap_verify.py     # build + discriminate, writes tasks_synth_gap/
python3 scripts/synth/audit.py # with ROOT repointed at tasks_synth_gap
```
