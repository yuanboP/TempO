# Round 5 — hostile AAAI review, aaai-v3-7page/main.tex

## Round-4 fixes: VERIFIED, do not re-audit
All recomputed from source, all exact. **Tier-matched w:** Sol/Terra over medium+xhigh+ultra+max, 52 trials each — Terra 48/52=0.923 vs Sol 45/52=0.865 at w=1 (lead = 3 trials), both 24/52=**0.4615** at w=0. **362 repool:** 49% / 38% clean / 56% burned; 3 never-rotted (14–25 correct), 6 between. **Contamination grades** 6/2/5 = cb_clean15 minus okhttp+pixijs. **Frame n=18:** F1=4, 78%; second coder 4/10/4/0 → 78%; 83%/89%, κ=0.73/0.68 (script reproduces exactly). **Ladder:** 19-vs-7, 8 improved / 0 worsened, p=0.0078→0.008, Holm 0.023/0.031/0.25; five of six flips R-in-both-baselines (redis is the C/R one). Every Table-1 cell, N=304, 0.69–0.92 / 0.17–0.50, 77%, 49-vs-10, Luna-ultra 14%, 4 widest-band models; 22/45 aware, median 30%, 36% command, 0 spontaneous; compliance 10/15 blind @19% → 15/15 @1.1%; overlap median 0.41, 57.6%<0.5. Arithmetic discipline is now good. What remains is **pool definition**, again.

## LETHAL

**1. Table 1 prints `--` for two cells that were run, one of them the best cell in the paper. (L510–517, L528–533)** `jobs/fable5-xhigh-19` ran 2026-07-25 20:21–21:35 — *after* the 07-24 21:17 repaired-oracle boundary — with a byte-identical scaffold to fable5-high-19 (`claude-code`, `disallowed_tools=WebSearch,WebFetch`; only `reasoning_effort` differs). All 13 headline verdicts resolve: **P9 / R4 / C0, WSS 0.846**, higher than any cell in Table 1. `jobs/sol-high-clean19` (P5/R6 on 11 resolved) is likewise `--`, while Terra's *high* cell (n=11, its worst, 0.50) is kept. Consequences: Fable's pooled rot becomes 13/35 = **37%**, so `\RotLo` and the abstract's "41%–82%" are wrong; Fable's *Best* becomes 0.85, not 0.69; and L492's "the four effort tiers the two share" is false — Sol and Terra share *five*.
**Fix:** include both cells and re-derive `\RotLo`/Best/N/the matched pair, or state the exclusion rule in the caption and show it applies symmetrically. Dropping a model's strongest tier while keeping a rival's weakest is the one move a benchmark paper cannot make.

**2. The 362-trial pool discards in-epoch verdicts that Table 1 itself uses. (L409–411)**
> *"362 trials, the \Ntrials{} of Table~\ref{tab:main} plus per-cell refills"*

`per_task_headline.py` resolves a verdict *only* through the four regrade maps, so trials graded natively under the repaired oracles — never re-adjudicated because they never needed it — are silently dropped. `sol-xhigh-c13v2` supplies Table 1's Sol-xhigh cell (P8/R5/C0, reproduced exactly from its own verifier output) but contributes **1 of 13** trials to `per_task_headline.json`. 362 is thus neither superset nor subset of 304. Re-running with "regraded verdict, else raw verdict if the trial post-dates 2026-07-24 21:17" restores 25 net trials (387) and moves: composer-search 0P/0R → **0P/2R** (it *does* have correct solutions), jinja 100→**90%**, svelte 100→**93%**, ibis 48→44%, shapely 65→61%, overall 49→47%, burned 56→**53%**. L580–582 becomes "of the **thirteen** tasks with correct solutions, three are never rotted, **two** are always rotted, **eight** fall in between."
**Fix:** add the post-boundary raw-verdict fallback, regenerate the file, restate §5's decomposition and §3's split from it.

**3. The paper's sharpest sentence is falsified by a cell inside its own Table 1. (L585–587)**
> *"The three always-rotted tasks are the sharpest case: no model, at any effort tier, ever produced an efficient solution for them without being prompted"*

`sol-xhigh-c13v2/perfprep-svelte-style-directives` = `PASS(efficient)`, unprompted, in-epoch, in Table 1. `fable5-xhigh-19` passes **jinja and svelte** unprompted. Only redis survives the claim (its one PASS anywhere is `oracle-check-r2`, a calibration run). L838's *"two are tasks that no unprompted model--tier in the entire study ever passed"* fails on jinja identically.
**Fix:** "Two tasks (redis, composer) are rotted by every correct solution in the pool; jinja and svelte are passed unprompted only by one high-effort cell each. Redis is unlocked by the sixty-word instruction in one of two waves."

## SERIOUS

**4. Two errors in one sentence — the paper's self-flagged weakest number. (L418–420)**
> *"three of the five clean tasks are never rotted by anyone and one has no correct solutions at all, so the 36\% rests on two tasks"*

(a) **36% contradicts the 38%** of L412, eight lines up — a stale pre-repool value. (b) The clean five are cement-file-log, cement-generate-vars, composer, crystal, ibis: **two** are never rotted, not three, and 3+1+2 = 6 > 5. Under fix #2 composer is not correct-solution-free either.
**Fix:** "two of the five clean tasks (crystal, ibis) carry nearly all of its rot; two contribute none and composer two regressions on 31 trials, so the 38\% rests on three tasks."

**5. The residual-failure claim does not follow, and its source file is epoch-mixed. (L866–869)**
> *"every residual failure under the repaired oracles is a trial that \emph{had} written a quantitatively correct budget and regressed anyway"*

Wave-1 h3's residual headline failures in `o1_wave_verdicts.json` are composer = **FAIL(correctness)**, redis = R, svelte = R: one of three is not a regression. Compliance was coded on wave 1 only, so the claim cannot span "both treated waves". And `h3_compliance.json`'s own `verdict_pass` column is pre-repair, disagreeing with the repaired verdicts on **cement-file-log, ibis and svelte** — the cited file is still the round-3 artifact even though the sentence now dodges it.
**Fix:** "all fifteen treated trials wrote a budget, so each of the three wave-1 residual failures failed *with* a correct budget in hand — two by regressing, one by breaking the feature." Regenerate or drop `verdict_pass` in the release.

**6. Table-1 cells are pass@any over two waves; the setup says single attempt. (L463 vs L409)** Terra-medium (P5/R7/C1) is exactly the best-of-2 union of `terra-med-clean19` (2/13) and `terramed-clean` (5/13); most GPT cells have two jobs, the Claude/Grok cells one. Pass@any is upward-biased and undisclosed, and it directly contradicts *"a single attempt per task, no retries."* **Fix:** state the rule and mark which cells are pooled, or report per-wave.

**7. Funnel arithmetic: `2{,}000 \rightarrow 39` (L296) vs "admitted 41 tasks in total" (L362).** Reconcilable only through the two frozen tasks, which the table never mentions — and L362 makes admission *require* the smoke test that pair failed. **Fix:** "2,000 → 41 admitted (39 released)"; L362 "…of which two were later frozen when their instruments resisted repair."

**8. The memorization audit reports 2 high-overlap cases; the data has 15. (L423–424)** `diff_similarity.json`: 15 of 85 passing trials exceed 0.90 verbatim recall, **nine at exactly 1.00** (celery ×9, crystal ×2, pixijs ×4) — 18% of the audited set, not "two $\sim$98\% overlaps." **Fix:** report 15/85, note the concentration on three tasks, keep the in-context-mirroring explanation for the 1.00 cases, and let the post-cutoff set carry the claim as it already says.

## MINOR
- **L593–596** "23 pass-rate points (5/13 to 8/13)" is exactly the 2/13→5/13 same-condition swing the paper reports at L797. One clause tying them inoculates all of RQ3.
- **L449** "medians rise from 6.6k … to 27.2k" — non-monotonic (ultra 14.2k < xhigh 18.1k); say "range".
- **L625–627** frame 32 → 18 accounts for the 8 now-passing but not the 6 frozen-task trajectories.
- **L866 vs L843** the compliance result is stated twice, 25 lines apart. Cut the first.
