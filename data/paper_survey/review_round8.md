# Round 8 — paper/aaai-v3-7page/main.tex @ b54d2e3 (2026-07-26). Line numbers = .tex lines.

## Round-7 items
(a) **OK** — `per_task_headline.py`: 358 trials, rot 47% / clean 38% / recallable 52%; L404–406, L482, L554 match.
(b) partly, see R8-4. (c) **OK** — L286 268, L162/164 0.69–0.90 & 0.27–0.50, L437–440, L1076 "seven models", L450 16%.
(d) **OK** — headline-only median 4 files / 79.5 lines → 4/80 (but R8-11). (e) partly, R8-7. (f) landed but broke a
claim, R8-2. (g) **OK** — L1108–1114 is the round-7 text. Also re-verified exact: taxonomy 4/9/4/1 vs blind 4/10/4/0,
both 78%, κ=0.733/0.679, 83%/89%, 7/18 flagged, 8 dropped; awareness 45 traj / 22 aware / median 0.30 / 36% command /
0 unprompted; ladder 2+5, 8+7, 6+6, 10+9, 19-vs-7, 8 improved 0 worsened, 6 flips of which 5 R-in-both; sibling
3+5→7; closed-book 6/2/5; Fig. 1 has 7 bars whose shares (0.27/0.54 … 0.50/0.35) reproduce the 268-cell pool exactly,
including "six wider, one tie, four at-least-as-wide, 13–63 trials"; rebuild reproduces 5/19 cells, max gap 3.

## Objections (each replacement is length-neutral)
**R8-1 (major) L1108–1114, feeding abstract L81–83 and L162–164.** The paper concedes Table 1 is unreproducible cell
by cell but not that the **headline ranges move**: `rebuild_table1.py` over released artifacts gives rot **36–63%**,
w=1 **0.67–0.92**, w=0 **0.29–0.59** — every quoted endpoint shifts 2–9 pts. And `verify_paper_numbers.py` checks the
paper only against `table_final_standard.json`, the file the rebuild contradicts in 14/19 cells, so "all headline
macros match canonical data" is circular. → replace "and the rest to within three verdicts, and" with
"the rebuilt ranges being 36--63\% rot and 0.67--0.92/0.29--0.59, and".
**R8-2 (major; newly broken by fix (f)) L830, L833–834, L859–860.** With "Reuse admonition 9/13" now in Wave 2 it
**ties** the cost-envelope's 9/13 there, so caption "the procedural cost-envelope is best in both waves" and text
"the best arm in both waves" are false. → caption "…is at the top of the ladder in both waves"; L859–860
"\HThreePass{} mean, the top arm in wave 1 and tied in wave 2."
**R8-3 (stale eight-model number) L411.** "two regressions in 31 trials" — composer-search is P0/R2/C27 = **29** in
the 358 pool; 31 only with the two purged Grok trials. → "in 29 trials".
**R8-4 L558.** "3\% … against 85--92\%" mixes definitions. Strict (regrade-mapped ∪ graded after the 07-24 21:17
boundary): Grok 1/36 = 3%, others **85–91%** (Opus 5 / Sonnet 5 / Opus 4.8 85%, Terra 91%). Loose (exempting the one
unmodified task, as `per_task_headline.py` does): Grok **11%**, others 92–99%. → "against 85--91\%".
**R8-5 (round-7 objection not fixed) L261–263, L413–414.** The overlap audit still uses the mixed 85-trial pool with
4 non-headline `pixijs` trials. Headline-only: **81** trials, **60%** below half overlap (median **0.25**), **11**
above 90% of which ten exact, on **two** tasks not three — recomputing *helps* the paper. → L261–263 "across 81
passing headline trials audited …, 60\% reproduce less than half of it verbatim (median 0.25)"; L413–414 "11 of 81
audited passing trials … they concentrate on two tasks".
**R8-6 L477 (and L476–489).** "one verdict per model--tier--task cell (\Ntrials{} cells)" — the table *displays* 304
cells; 268 is the above-the-rule subset. "Three pools appear in this paper" also leaves the Grok row's 36 trials in
no named pool. → "(\Ntrials{} cells above the rule, plus the 36 reported separately)".
**R8-7 L427.** "38\% and 44\% … at or just below the low end": 44% is *inside* 41–67%. → "---straddling the low end
of the headline range, but unmistakably the same phenomenon."
**R8-8 L536 + caption L547–549.** Caption defines *Best* as "a maximum over each model's available tiers", but the
Grok row's 0.54 is the **pooled** WSS (tier max 0.55). → "…available tiers---pooled, for the row below the rule".
**R8-9 (the one real coherence break) L199–200, L597, L1118.** "every evaluated model produces correct-but-rotten
solutions in \RotLo{}--\RotHi{}", "every model rots \RotLo{}--\RotHi{}", "every model we evaluated … in
\RotLo{}--\RotHi{} of cases" are all false of the eighth evaluated model, sitting at 82% in the same table.
→ "every re-adjudicated model", "each of the seven rots", "every model we could re-adjudicate".
**R8-10 L450–452.** "50 attempts (16\% of the seven-model total)": 50/(268+50) is against the *cell* pool while the
lost items are trials (12% of the 358 pool), and no released artifact reconstructs the 50. → "(16\% of the 318
seven-model cell attempts)".
**R8-11 L287.** "Median upstream fix, files / lines & 4 / 80" is a median over **10 of 13** headline tasks
(composer-search, ibis, redis absent from `diff_similarity.json`); exact 4 / 79.5. → "…files / lines (10 tasks)".
**R8-12 L106.** "Every trial, by outcome" — the bars are the 268-cell pool, not the 358-trial pool used two sections
later. → "Every Table-1 verdict, by outcome".
**R8-13 L470–474.** "one model passed 8 of 31 trials under its vendor's own agentic CLI and 0 of 15 … under a shared
scaffold" — that model is the separately-reported one, whose Table 1 row reads 6 of 36; two pass counts, no pointer.
→ delete "on the same tasks", append "(a first-wave sweep, not the row of Table~\ref{tab:main})".
**R8-14 L867–868.** "Holm correction across the three treated arms" while the ladder now shows **four** treated
rungs. → "across the three two-wave arms".
**R8-15 (no edit).** `page_budget.py`'s 7.01p is a word-count estimate; `main.log` shows the only real compile is the
fallback single-column preamble (13 pp.). No `aaai27.sty` build exists, so the 7-page claim is untested.
