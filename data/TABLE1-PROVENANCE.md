# Where Table 1 and the artifacts disagree — precise attribution

The paper currently discloses this as "our rebuild script reproduces 5 of its 19
cells exactly and the rest to within three verdicts". That is true but
uninformative. An independent per-cell reconstruction (`scripts/fig_cellgrid.py`,
which rebuilds the grid from `jobs/` using the same epoch rule as
`per_task_headline.py`) reproduces 5 of 19 configurations exactly and attributes
the whole gap to **two specific causes**.

## Cause 1 — 18 `jinja-title-brackets` trials carry pre-repair verdicts

29 jinja trial directories exist across the scoring jobs. Under the epoch rule
(use the re-adjudicated verdict, else the trial's own verdict only if it was
graded after the 2026-07-24 21:17 oracle boundary) only **11 resolve**:

| source | n |
|---|---|
| re-adjudicated in a regrade job | 9 |
| natively graded after the boundary | 2 |
| **graded before the boundary, never re-adjudicated** | **18** |

jinja is one of the oracles the E1–E6 audit repaired (the count was off by 1000x).
Its cell nevertheless appears for nearly every configuration in
`data/table_final_standard.json`, so that column mixes oracle epochs — which is
the one discipline the paper says it never violates ("Verdicts from different
oracle versions are never mixed").

Affected jobs, one trial each: sol-med-clean19, solmed-clean, sol-high-clean19,
sol-max-clean19, solmax-clean, solultra-refill, terraultra-refill,
luna-xhigh-clean15, luna-xhigh-clean19, luna-max-clean19, lunamax-clean,
fable5-med-tier1, fable5-high-19, opus5-med-19, opus5-high-tier1,
opus48-med-clean19, sonnet5-med-clean19, sonnet5-high-clean19.

jinja rots in 9 of the 10 resolvable correct solutions, so these 18 cells push
the table's regression count up: summed over configurations the table carries
**+13 R and −4 P** relative to the epoch-clean reconstruction.

## Cause 2 — the `fable5-xhigh` configuration is absent from the canonical file

19 trial directories exist under `jobs/fable5-xhigh-19/`, and the configuration
has no row in `table_final_standard.json`. This is the missing cell already
flagged in MORNING-TODO (P9/R4/C0, the best single cell in the study).

## What it does to the headline numbers

| quantity | as published | epoch-clean reconstruction |
|---|---|---|
| per-model rot range | **41–67%** | **33–63%** |
| pooled rot | 52% | 43% |
| w=1 (any correct solution) | 0.69–0.90 | 0.67–0.92 |
| w=0 (efficient only) | 0.27–0.50 | 0.29–0.60 |
| cells | 268 | 258 |

The paper already states the rebuilt ranges as "36–63% rot and 0.67–0.92 falling
to 0.29–0.59", which is close to this reconstruction; the residual difference is
the fable5-xhigh cell, which the released rebuild script and this one treat
differently.

**The direction matters: every correction makes the reported rot rate lower, not
higher.** The published 41–67% is the conservative end of the discrepancy — the
phenomenon is not being overstated by it — but the range is not reproducible from
the released artifacts as it stands.

## The fix, and why it was not applied

Re-adjudicating the 18 jinja trials under the repaired oracle would close Cause 1
and make Table 1 reproducible. It is a small deterministic job (one task, 18
workspaces). It is not applied here because it moves a headline number that
appears in the abstract, and that is the author's call, not an overnight edit.

Until then `paper/figs/cellgrid.pdf` is **not referenced from any branch**: it is
a per-cell view of the same scoreboard and would visibly contradict Table 1.
