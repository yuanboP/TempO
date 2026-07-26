# Round 7 — paper/aaai-v3-7page/main.tex @ sha 2cd0725 (2026-07-26 12:36)

The .tex changed twice mid-review; line numbers are against sha 2cd0725.

## (a) Grok exclusion: structurally landed, numerically half-done
Verified from `table_final_standard.json`: 304−36=**268**; 7-model rot .409–.667 (41–67%);
w=1 .692–.905 (0.69–0.90); w=0 .269–.500 (0.27–0.50). Rule + `$^\ddagger$` present (L533/535);
Fig. 1 excludes Grok and its caption (6 wider/1 tie/4 at-least-as-wide/13–63 trials) recomputes
exactly; RQ1's 74% and "six of seven" are right. Survivors computed over eight models:

- **L286** `Scored trials … & 304` → `268 (7 models; 36 further Grok-4.5 trials reported separately)`.
- **L159/161** "0.69--0.92 … 0.17--0.50" — 0.92 and 0.17 are Grok's → `0.69--0.90`, `0.27--0.50`.
- **L439** "\Nmodels{} models (seven frontier, one previous-generation)" renders "seven = seven+one"
  → `eight closed-source models (seven frontier, one previous-generation), seven of which enter every quoted range`.
- **L1074** "the rot *measurement* covers eight models" contradicts L559 → `covers seven models (an eighth is reported below the rule)`.
- **L478** "Table 1 … (\Ntrials{} cells)" — the table displays 304 → `(304 cells, of which the \Ntrials{} above the rule feed every quoted range)`.
- **L450** "50 attempts (14\% of the total)" is 50/354, i.e. 304-based → `(16\% of the seven-model total)`.
- **L558–559 is false.** The row's source jobs reconstruct exactly (`full-grok-native`+`m2-grok-both`
  +`grok-newtasks`+`fill-grok-med`+`refill-grok` = 36 trials, P6/R27/C3). Repaired-epoch coverage
  (regrade-mapped ∪ natively post-boundary) is **3%**, and **92–94%** for every other model — not
  10% and 61–73%. → `3\% of them fall in the repaired epoch, against 92--94\% for every other model`.
  (Good news: no ablation arm is in the row; `ablation-grok-hinted` P4/R7/C1 is correctly absent.)

## New: the exclusion opened a pool leak
- **L404/481/553** The 387-trial pool behind "rot 47% / 38% clean / 53% recallable" and the per-task
  decomposition contains **28–29 Grok-4.5 trials** (`grok-{low,medium,high}-c13`, 100% post-boundary,
  P0/R2/C26) — a model "excluded from every range quoted in this paper", run under the *shared*
  scaffold disowned at L470–474. Without them: **n=358, 47% overall, 38% clean, 52% recallable**;
  every qualitative claim survives. Replace `387`→`358` (three sites) and `53\%`→`52\%` at L405.
  Note the sting: those 28 are the only Grok trials the paper *can* grade, and they score 0/28 pass,
  so "could not be re-adjudicated" is true of the row and false of the model.

## (b) "two of them are unlocked" — CORRECT
From `o1_wave_verdicts.json`: sharpest four = composer-search, redis (rot 100%), jinja (P=1),
svelte (P=2). Under the envelope arm jinja passes in both waves, redis in one, composer and svelte
never. **Two.** Also re-verified exactly: baselines 2/13+5/13, envelope 10/13+9/13, 19 vs 7
wave-tasks, 8 improved / 0 worsened, exact Wilcoxon p=0.0078→0.008, Holm 0.023/0.031/0.25, six
0→pass flips of which five were R in both baseline waves.

## (c) Table 1 still not reproducible; the claim is still overstated
`rebuild_table1.py` reproduces **5 of 19 cells**, and L1108's "the rest differing by one or two
verdicts" understates it: Sol max rebuilds 9/2/1 vs canonical 6/4/3 — a **three-pass** gap, exactly
the noise floor the headline ablation claim is measured against (L634). Two further holes: `CELLS`
has **no Grok-4.5 entry**, so the row that now carries a provenance footnote has no released
provenance; and the Sol-High cell named at L551 is absent from `CELLS` too. Replace L1102–1109 with:

> A third party can re-grade our artifacts, run any new model on the benchmark, and recompute the
> contamination split, the per-task decomposition, the failure taxonomy, and the intervention ladder
> and its significance tests exactly from the released verdicts. The scoreboard of Table 1 is the
> exception: it was assembled over the course of the study, our released rebuild script reproduces
> 5 of its 19 cells exactly and the rest to within three verdicts, and the trials behind the
> Grok-4.5 row cannot be attributed to a job at all. We release the script and its per-cell diff so
> the discrepancy is auditable, and we do not claim Table 1 is reproducible from the artifacts.

## Other
- **L287** "Median upstream fix, files / lines 6 / 98" sits under *Headline set* but is computed over
  the 11 tasks in `diff_similarity.json`, which include non-headline `pixijs-justify-spaces` and omit
  composer-search, ibis, redis. Headline-only median is **4 / 79.5**. Same defect in the 85-trial
  overlap audit (L263, L419): 4 of the 15 >90% trials are pixijs. Relabel the pool or recompute.
- **L427** "38\% and 44\% … at the low end of the headline range" — 38% is *below* 41%
  → `at or just below the low end of the headline range`.
- **tab:ladder (L826)** "Reuse admonition 9/13" is in the Wave 1 column, but the only such job is
  `terra-med-hreuse-k2`, i.e. wave 2. Move the cell.
- Verified exact: taxonomy 4/9/4/1 vs blind 4/10/4/0, both 78%, κ=0.73/0.68, 83%/89%, 7/18 uncertain
  (the blind coding is `second_coding_A ∪ B` restricted to the 18 kept cells — the two files are
  disjoint halves; say so in the release notes); 45 trajectories / 22 aware / median 30% / 36%
  command-channel / 0 unprompted; closed-book 6 burned, 2 risky, 5 clean; control 5/11 both configs
  with 38% and 44% rot; Terra-vs-Sol 0.92/0.87 and 0.4615 tie; Luna-ultra 14%; noise floor 3.
- `page_budget.py` puts this branch at ~7.00p: every replacement above must be length-neutral.
