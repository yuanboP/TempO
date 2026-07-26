# Release notes — RotCodeBench artifacts

## Trajectory coding
- `data/f_taxonomy.json` — first coding, all 32 originally-failing trajectories.
- `data/f_taxonomy_repaired.json` — the frame the paper uses: the 18 of those that
  still fail under the repaired oracles, plus the 14 excluded (8 now-passing,
  6 on the two frozen tasks).
- `data/second_coding_A.json` and `data/second_coding_B.json` — the blind second
  coding. **These are disjoint halves of one pass** (16 trajectories each, zero
  overlap); their union is the full 32, and the agreement statistics in the paper
  are computed over `A ∪ B` restricted to the 18 kept trajectories.
  The second coder is a separate language model, given the scheme and the raw
  artifacts but not the first coding.

## Verdict pools (see "Which trials are in which pool" in the paper)
- Table 1: one verdict per model–tier–task cell; cells run twice use pass@any.
- Per-task and contamination figures: 358 individual headline trials, excluding
  the ablation arms and the separately-reported model.
- Ablation arms: compared only against each other.
- Every trial is from the repaired-oracle epoch (boundary 2026-07-24 21:17):
  re-adjudicated where an oracle changed, natively graded where it did not.

## Known artifact limitation
`scripts/rebuild_table1.py` reconstructs Table 1 from the job tree and reproduces
5 of 19 cells exactly, the rest to within three verdicts; the trials behind the
separately-reported row cannot be attributed to a job. The script and its per-cell
diff (`data/table1_rebuilt.json`) are released so the discrepancy is auditable.
Every other number in the paper is recomputed by the released scripts and
reproduces exactly — run `scripts/check_paper_vs_data.py` to verify.

## Guards
`verify_paper_numbers.py`, `check_paper_vs_data.py`, `check_branch_consistency.py`,
`page_budget.py`. All four pass on the released state.
