# Paper structure — what is wrong and what replaces it

## The defect

Section 3.4 mixes two kinds of claim that need different evidence and different
positions in the paper.

**Instrument construction** is a property of the oracle alone. It reads no model
output, so it can be stated before any model has run: the six failure modes, the
two-reference calibration, the pinned dependencies, the 25 reproduced constants.

**Empirical validity** needs the grid. Memorization, gap magnitude, the post-cutoff
control and the per-patch regression check all consume evaluated outputs. They
currently sit in §3.4, before §4 defines what was run. A reader meets "130 of 148
cost gaps" before learning that there are 442 cells.

The AI reviewer named this directly: "Section 3.4 introduces model-output counts, gap
magnitudes, memorization results, and the post-cutoff evaluation before Section 4
defines the experimental grid."

A second defect is the figure on p.6. It draws 148 -> 147 -> 145 as a flow chart with
two gate boxes and a conclusion box. The sentence "agents reach the mechanism in 147 of
148 runs and 145 never connect it to cost" carries the same content in one line, and
the figure occupies a quarter column. A figure earns its space by showing what prose
cannot.

## The structure

```
1  Introduction
2  Related work
3  RotCodeBench                      ← construction only; no model has run yet
   3.1  What a task is               (anatomy, the worked example)
   3.2  Mining and admission         (651 -> 17, the gates in order)
   3.3  The cost oracle              (black-box, non-timing, two references)
   3.4  Instrument validity          (six failure modes, 25 constants, calibration)
4  Experimental setup                ← the grid is now defined before it is used
   4.1  Models, scaffolds, protocol
   4.2  Metrics and verdict algebra
5  Results                           ← outcome
   5.1  Rot is present in every system
   5.2  Effort lowers it and does not remove it
   5.3  Tasks are not uniform
6  Is the measurement sound?         ← MOVED HERE from 3.4: needs the grid
   6.1  Is a gap a contract violation?   (pre-change comparison, 7 exclusions)
   6.2  Is it recall?                    (closed-book, overlap, post-cutoff)
   6.3  How large are the gaps?
7  Where the constraint disappears   ← process
   7.1  Two observable gates
   7.2  When cost reasoning appears      ← the new figure lives here
8  Naming the invariant: an ablation ← intervention
9  Discussion and limits
```

The move is one block: §3.4's output-dependent paragraphs become §6, after the results
they depend on. Everything a reader needs to interpret Table 2 is in §3 and §4;
everything that asks "but is the measurement real?" is in §6, where the reader has the
numbers in hand to judge the answer.

## Figures

| Figure | Carries | Verdict |
|---|---|---|
| 1 composition by model and task | the three-way split, and that tasks are not uniform | keep |
| 2 construct + worked example | what the benchmark measures, end to end | keep |
| 3 cost-gap magnitude | that the gaps are large, not marginal | keep |
| 4 validity panel | memorization does not explain it | keep, move to §6 |
| 5 two-gate flow chart | three numbers, as boxes | **replace** |
| 5' when cost reasoning appears | timing: median record 12 vs 36, and 149/199 silent | **new** |
| 6 intervention | the paired shift in all six configurations | keep |

The replacement is `scripts/fig_when.py`. Among the 199 efficient trajectories, 50
record where cost reasoning first appears. Those coded P1 -- reasoned before writing --
reach it at a median record of 12; the rest at 36, after the code exists. The other 149
never reach it at all. That is a claim about *when* awareness forms, and it cannot be
made in a sentence.
