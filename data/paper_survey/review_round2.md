# Round-2 review — aaai-v3-7page/main.tex (hostile but fair)

Round-1 fixes (arithmetic, oracle epoch, citations, blind second coding) are accepted and not re-raised.

Re-verified clean against the data this round, do not touch: Table 1 (all 24 cells, N=304, rot 41–82%), the 27%/73% ladder means, the second-coding paragraph (66%/κ=.507, 88%/κ=.668, 11 disagreements with 10 in one direction, 78% vs 72%), the awareness instrument (22 detectable onsets, median 30%, 36% command-channel), h3 compliance 15/15 median 1%, baseline blind 10/15 median 19%. The second-coding paragraph is the best-argued passage in the paper; leave it alone.

## A. Claims logically unsupported by what the paper itself says (ranked by lethality)

**A1. The contamination robustness number is self-contradictory and not derivable from the canonical scoreboard.** L331–333: "re-deriving rot on only the seven non-recallable tasks moves each model's rot rate by at most ten points and leaves the range wide (33--67\%)". Headline max is 82%; 82 − 10 = 72 > 67, so the two halves cannot both hold unless a model is dropped — and one is: the 82% model has zero correct solutions in the generating analysis (`scripts/o2_clean_subset.py`, which prints `<<< MISMATCH` against `data/table_final_standard.json` on all 24 cells and aggregates pass@any-per-task, not per-trial, so it is not even on the headline's scale).
*Fix:* recompute clean-subset rot per model from the canonical per-trial verdicts; print all-13 vs clean side by side in a two-column table; state which models have too few correct solutions to estimate, including explicitly the highest-rot one.

**A2. "Seven non-recallable tasks" (L331) is false as stated.** `data/cb_clean15_verdicts.json` grades three levels; of the 13 headline tasks 6 are BURNED, 2 RISKY (celery, redis), 5 CLEAN. The "seven" set is 5 clean + 2 *risky*. *Fix:* "the upstream fix of 6/13 tasks is verbatim-recallable and 2 further tasks are partially recallable; on the 5 fully clean tasks rot is X–Y%."

**A3. The WSS weight-inversion showpiece violates the paper's own scaffold rule and its own CIs.** L400–405 ("at $w=1$ ... the highest-rot model in our pool ranks *first*, while at $w=0$ ... the same model ranks last"), echoed at L826–827. The w=1 winner is C1 at 0.917 with A2 second at 0.905 — a cross-provider, cross-scaffold ranking, which L436–437 forbids ("rankings are never compared across scaffolds"), on a 0.012 gap against the 0.12–0.23 bootstrap half-widths you state at L442–444. C1 is alone in its scaffold, so this cannot be restated within-scaffold.
*Fix:* use the within-scaffold inversion that does hold in your data (A2 above A1 at $w{=}1$, 0.905 vs 0.865; below it at $w{=}0$, 0.413 vs 0.462): "Within a single fixed scaffold the ranking already inverts: the model that leads on pure functional correctness ($w{=}1$) falls behind on strict efficiency ($w{=}0$), because it converts correctness failures into regressions rather than into passes." Delete the "first/last" phrasing and the L827 echo.

**A4. "the regressed share of failures \emph{rises} with reasoning effort" (L468–470) is false in your data.** Pooled R/(R+C) by tier: medium .76, high .80, xhigh .89, ultra .61, max .73 — non-monotonic, ultra lowest of all. *Fix:* drop the clause or state the true weaker claim, "regressed solutions outnumber correctness failures at every tier (0.61–0.89 of failures)."

**A5. "six of seven models and tie for the seventh" (L465–467) — you evaluate eight.** Data: 6 models with R>C, *two* ties (B2 11/11, B4 4/4). *Fix:* "for six of eight models and tie for the remaining two."

**A6. The paper's only significance test is the best of eight pairings, one-sided, uncorrected, anchored on the wave the paper just called noise.** L692–696 pairs the 2/13 baseline with a 9/13 arm ("improves 7 and worsens none, $W{=}28$, $p{=}0.008$"); from `data/o1_wave_verdicts.json` the four cost-envelope pairings are 8:0, 7:0, 5:0 and 5:1, and L686–688 has just said "single-wave orderings are noise." *Fix:* label the test one-sided; run it on per-task pass counts pooled over both waves (0/1/2 per task, exact Wilcoxon or McNemar); report all four pairings in the caption; Holm-correct across the four arms. If it survives, the claim is far stronger; if not, downgrade to "consistent in direction across two waves" and drop the p.

**A7. The "second model family" replicating the intervention is a sibling variant of the same base model.** L697–699. `luna-*` and `terra-*` are two variants of one provider's one base model, presented in Table 1 as A2/A3 under one provider and one scaffold. You disclose relatedness for B4 (L438) but not here, so the reader concludes cross-family generalization from one base model. *Fix:* disclose in Table 1's caption that A1–A3 are variants of a common base model, and rewrite as "a sibling variant of the same base model moves in the same direction ...; generalization to other families is untested."

**A8. The "human–agent gap" is circular.** L124–128: "by construction it passes every task, so the distance between it and the best model--tier configuration we measure (0.81 of a possible 1.0) is a human--agent gap." Admission *requires* $\Omega(y^\star)=$Pass (L251), so the quantity is fixed by construction; it also mixes the half-credit WSS convention into a "human" score. *Fix:* "the upstream fix is an existence proof that an efficient solution was reachable, not a measured human baseline" — delete the 0.81 gap claim.

**A9. The Best column is a max over unequal tier counts.** A2/A3 max over 5 cells, B1–B3 over 2, B4/C1 over 1; the headline 0.81 (L128, L420) is the max of four noisy cells whose CI half-width you state as 0.12–0.23. *Fix:* caption sentence — "Best is a maximum over each model's available tiers and is upward-biased for models with more tiers" — and quote pooled WSS beside it.

## B. Writing that invites misreading

**B1. L605–607 is ungrammatical, and it is the topic sentence of the depth contribution:** "The headline is the 72\% majority beyond F1---but it splits is that the mechanism was in the agent's context and went unused". *Fix:* "The headline is the 72% majority beyond F1: the mechanism was in the agent's context and went unused."

**B2. Abstract L83–84 says awareness "was always triggered by just-read code"; 4 of the 22 onsets were triggered by recall of the upstream fix** (`INDEX.json`: code-mirror 18, upstream-recall 4) — the figure caption (L572) and body (L632) get this right, only the abstract overstates. *Fix:* "detectable cost-awareness always followed something just read or recalled, and was never observed to arise unprompted." Separately, `upstream-recall` in 4/22 onsets is direct in-trial evidence of memorization: add one clause to §3.4 acknowledging it and noting it biases rot downward.

**B3. L146–149 has a double comma and duplicates §6:** "(F2 $=10$, F3 $=11$, F4 $=2$),, with a minority ...". Fix the typo and cut the per-class counts from the intro (they recur at L604).

**B4. L316–318 "repair re-adjudicated 456 historical verdicts" invites "456 > your 304 trials".** *Fix:* "456 verdicts across all waves and arms (of which N fall in the 304-trial headline pool)."

**B5. Abstract L76 lists "wall time" as an oracle instrument, but P4 (L227–231) accounts for all 13 headline tasks as count-based (10 compute + 1 memory + 1 network + 1 write amplification).** If no headline task is wall-time graded, that is a *strength*. *Fix:* add to P3 "no headline task is graded by wall time" and drop wall time from the abstract's list.

**B6. L703 "compliance analysis of all fifteen treated trials" sits in a paragraph whose every other number is /13** (`h3_compliance.json` is 15 first-wave tasks incl. the two frozen ones, 9/15 pass = the table's 9/13). *Fix:* "all fifteen first-wave trials (the thirteen headline tasks plus the two frozen ones)". Also replace "residual failures *typically* failing with correct budgets" with the count (6 of 15).

**B7. L481 "24 pass-rate points (38\% to 62\%)" is 3/13 = 23.1 points, and "$2.7\times$ measured-token increase" appears nowhere else** (L363 gives 6.6k→27k = 4.1× across the tier range). *Fix:* "23 points", and give the two tier medians that produce 2.7×.

**B8. L343: the control-set rot of 38% sits *below* the 41–82% headline range while the abstract (L79) says the rate "replicates".** *Fix:* "at the low end of the headline range."

## C. Genuine evidence gaps

**C1. The mechanism analysis silently includes the two tasks excluded from the headline for instrument failure.** L520 "all fifteen first-wave tasks"; in `f_taxonomy.json`, okhttp-alpn and pixijs-justify-spaces supply 6 of the 32 coded failures — 19% of the mechanism evidence comes from instruments you say could not be repaired. *Fix:* one sentence, and it helps you: restricted to the 13 headline tasks the seen-but-unused share is **77% (20/26)**.

**C2. It is never stated whether the second coder is human or another LLM (L594).** If both are LLM passes, κ measures self-consistency under correlated priors — and the second coder's collapse to F2 (19/32 vs 10) is consistent with that. *Fix:* say which; have a human code a random 12-trajectory subsample for the F1-vs-F2–F4 split only.

**C3. One attempt per task, no repeats (L373): every cell is a single sample, and nothing bounds run-to-run variance**, yet RQ3 (L479–486) and Fig. 2 lean on non-monotonic tier trajectories. *Fix:* re-run one model-tier ×3 seeds on all 13 tasks and report per-cell pass/rot spread; one such number defuses the entire "this is noise" attack.

**C4. Excluded-trial accounting is missing.** L365–368 drops rate-limit/harness losses as verifier-error without a denominator, and never says how 30-minute timeouts are scored — silent dropping favours slow models. *Fix:* report attempted vs scored per model and state the timeout policy.

**C5. No per-task decomposition, so "universal across models" (L473) is not separable from "two or three tasks everyone rots".** *Fix:* a 13-row per-task strip (pass/reg/corr counts) in the main paper — `data/_task_verdict_stats.json` already has it — plus one sentence on the spread.

**C6. Mechanism↔intervention coherence is asserted, not shown.** F1 is 28% of failures and is a retrieval miss a cost-envelope prompt should not fix, yet the arm goes 27%→73%. *Fix:* re-code the treated trials' failure modes and report which classes converted; if F1 cases convert too, add the sentence that the instruction also changes exploration, not only awareness.

**C7. The 60-word prompt is never quoted** (only paraphrased, L688–690) though it is the paper's most reusable artifact. *Fix:* quote it verbatim in a small box; §D buys the space.

**C8. L820–821 "agents' own tests were written so as to accept the naive construction" generalizes from one exhibit** (log-file task, L639–645). *Fix:* quantify — of 32 trajectories, how many wrote self-verification, and how many of those assertions would have caught the regression.

**C9. The B4 footnote (L438–441) makes a generational claim from 9 vs 11 correct solutions** (44% vs 55%, a one-solution difference, Fisher p≈1), and the two cells have *identical* pass rates (5/13), so the asserted "generation of capability gain" is invisible in the table. *Fix:* delete, or restate as "the newer model converts correctness failures into regressions rather than into passes (pass rate unchanged at 5/13); with n=9 and n=11 correct solutions this is suggestive only."

**C10. L836 "Per-tier cells rest on 8--24 trials" contradicts the data and Table 1** (actual per-cell n ∈ {10, 11, 13}; Table 1's own bootstrap note says n=13). *Fix:* "10–13 trials".

## D. Structure, padding, and what to cut for 7 pages

- **The second-wave paragraph (L501–511) currently hurts: cut it or fix its explanation.** "these tasks defeat more solutions functionally, leaving fewer correct solutions available to rot" is a category error — rot is a *rate* conditioned on correct solutions, so a smaller denominator does not lower it. As written you hand the reviewer a lower band (22–50% vs 41–82%) plus an incoherent excuse. Either give the real selection argument with the verdict mix in numbers, or delete and rely on the post-cutoff control replication alone.
- **Cut the admission display equation (L250–258)** — 9 lines of underbraces restated in prose immediately below.
- **Move Table 3 (tab:rivals, L769–793) to supplementary**; the two related-work paragraphs already carry it. ~½ column.
- **Merge the three release enumerations**: contribution bullet 5 (L178–179), Reproducibility (L844–858), Supplementary (L877–883). Keep one.
- **"Beyond performance" (L809–814) restates P4**; reduce to a clause in Limitations. **Compress intro L140–153** to two sentences.
- These cuts pay for C5 (per-task strip), C7 (verbatim prompt) and the corrected A1/A2 contamination table with room left.

## The five most likely to sink the paper

1. The contamination robustness number (33–67%, "at most ten points") is arithmetically incompatible with the 82% headline and comes from a script that self-reports mismatch against the canonical scoreboard.
2. The WSS weight-inversion showpiece ranks across scaffolds — forbidden two pages earlier — on a 0.012 gap against the paper's own 0.12–0.23 confidence half-widths.
3. The single p-value is the best of eight baseline×arm pairings, one-sided and uncorrected, anchored on the very wave the paper calls noise.
4. "Seven non-recallable tasks" reclassifies two partially-recallable tasks as clean, and the "second model family" that replicates the intervention is a sibling variant of the same base model.
5. Two results-section claims are false against the paper's own data: "regressed share rises with reasoning effort" (non-monotonic, ultra lowest) and "six of seven models" (eight models, six wins, two ties).
