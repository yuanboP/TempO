# Round 6 — hostile AAAI review, aaai-v3-7page/main.tex (1124 lines)

## Round-5 fixes: ALL VERIFIED, recomputed from source
(a) **YES.** `per_task_headline.py` now falls back to the trial's own verdict when it post-dates the 07-24 21:17 boundary. Reproduces the paper exactly: pool **387**, rot **47% / 38% clean / 53% recallable**; 13 tasks with correct solutions, **3 never-rotted (16–27), 2 always-rotted (2 and 25), 8 between**. Group P/R: clean 61/37, risky 25/25, burned 72/80.
(b) Retracted — but the replacement is two-thirds true, see O2/O3. (c) **YES**: never-rotted = cement-file-log + cement-generate-vars; composer 2R/31; 38% rests on crystal+ibis. (d) **YES**: wave-1 h3 residuals = composer `FAIL(correctness)`, redis `R`, svelte `R` — "two regressed, one broke the feature" is now correct. (e) **YES**: 15/85 >0.90, **10 at exactly 1.00** (celery ×9, crystal ×1), concentrated on 3 tasks; median 0.41, 57.6% <0.5 — Round 5's "nine" was the error. (f) **YES** L550–552. (g) **YES** L296+L362. (h) **YES**: `recode_frame_repaired.py` prints "18 failing (was 32); dropped 8 now-passing, 6 unresolved" on okhttp-alpn + pixijs; 4/9/4/1, blind 4/10/4/0, 83%/89%, κ=0.73/0.68.
Also re-verified: ladder 19-vs-7, 8 improved / 0 worsened, six flips with five R-in-both-baselines; 27%→73%; contamination grades 6/2/5; 77% of failures; 0.69–0.92 / 0.17–0.50; page budget 6.96p.

## The escalated Table-1 cells: is the current caption honest?
**Not yet — it is one sentence short, and that sentence is load-bearing.** L552–557 now concedes two cells exist and that adding them moves the rot floor 41%→37%; I accept the "don't edit the scoreboard after seeing scores" principle. But the caption still implies the omitted cells sit outside the paper. They do not: `fable5-xhigh-19` and `sol-high-clean19` are both in `per_task_headline.py`'s SCORING list, i.e. **inside the 387-trial pool** that §3's split and §5's decomposition are computed from. Composer's *only two* correct solutions in the entire pool are `sol-xhigh-c13v2` and `fable5-xhigh-19` — so L603 ("All thirteen tasks have correct solutions") and L605 ("on 2 and 25 correct solutions") **depend on a cell Table 1 prints as `--`**, and no reader can discover that. Worse, `sol-high-clean19` is a fully re-adjudicated 13-trial cell (all 13 in `_regrade_o1_map`) while Terra-high (n=11) and Luna-high (n=10) are kept, so "the sweep as it was defined" is defined by neither completeness nor epoch.
**One sentence the caption needs, after L557:** *"The two are Claude Fable 5 at xHigh (P9/R4/C0, WSS 0.85, the highest cell in the study) and GPT-5.6 Sol at High (P7/R2/C2); both are already included in the 387-trial pool used for the per-task and contamination figures of Sections~\ref{sec:quality} and~\ref{sec:results}, so this table and those sections are not computed over the same trials."*

## LETHAL (new)
**O1. Table 1's Grok row — the sole source of `\RotHi{}=82%` — is pre-repair-epoch, and the paper says three times that epochs are never mixed. (L48, L537; contradicts L381, L1082.)** No post-boundary Grok job produces P6/R27/C3; the only jobs summing to it are `m2-grok-both`, `full-grok-native`, `grok-newtasks`, `grok-alltasks`, all graded 2026-07-21, and **none of those 36 trials appears in any of the four regrade maps** (687 distinct re-adjudicated paths checked). Same for `fill-terra-high` (07-21, the 0.50 cell, n=11) and `fill-luna-high` (07-22, the 0.60 cell, n=10): **57 of Table 1's 304 trials — 19% — are pre-repair verdicts.** When Grok *is* re-run after the boundary (`grok-{low,medium,high}-c13`, 07-25, 29 trials, 26 in the regrade maps) it scores **P0 / R2 / C27** — and those are the Grok trials in the 387 pool. So the abstract's 82% ceiling, its 0.92 functional ceiling and its 0.17 strict floor are all one model, all pre-epoch, and the paper's two pools disagree violently about that model.
**Fix:** re-adjudicate the three cells and reprint, or drop them and state *"Grok-4.5, Terra-high and Luna-high were graded before the oracle repair and could not be re-adjudicated; they are omitted from Table~1, and the per-model rot range over repaired-epoch cells is 41\%--67\%."* You cannot keep both the 82% and L1082's "never mix epochs."

**O2. L610: "three of them are unlocked by the sixty-word instruction" — only two are.** Across all 13 arms in `o1_wave_verdicts.json`, composer-search is `FAIL(correctness)` in *every* arm and svelte-style-directives is `FAIL(regressed)` in *every* arm; only jinja (both h3 waves) and redis (wave 2) flip.
**Fix:** *"Those four are the sharpest case, and two of them---jinja and redis---are unlocked by the sixty-word instruction of Section~\ref{sec:ablations}; composer and svelte are recovered by no rung of the ladder."*

## SERIOUS (new)
**O3. L608–610: "two more are passed unprompted only by a single high-effort cell each" — false for svelte.** Its two unprompted passes come from two *different* cells, `sol-xhigh-c13v2` and `fable5-xhigh-19`; only jinja has one.
**Fix:** *"...jinja is passed unprompted by exactly one high-effort cell, svelte by two."*

**O4. L633: "no configuration with a majority pass rate rots less than a third of its correct solutions" is falsified by the very cell L552 concedes exists.** `fable5-xhigh-19` = 9/13 passes with rot 4/13 = **31%**.
**Fix:** *"...no configuration in Table~\ref{tab:main} rots less than a third of its correct solutions, and the one archived cell above that pass rate rots 31\%."*

**O5. L507–508: "the four effort tiers the two share" is untrue on the paper's own admission.** `sol-high-clean19` exists (P7/R2/C2, fully regraded), so Sol and Terra share five.
**Fix:** *"Over the four effort tiers this sweep scores for both (52 trials each)..."*

**O6. L1095: "A third party can therefore ... check every number in this paper" is not currently true.** Re-deriving Table 1 from `jobs/` with the *fixed* resolver reproduces only 5 of 22 cells (Terra med/xhigh/max, Luna ultra, Sol xhigh); Sol-medium recomputes 7/4/1 vs 5/6/2, Sol-max 9/2/1 vs 6/4/3. The released `scripts/o2_clean_subset.py`, whose docstring says it "validate[s] against data/table_final_standard.json", now prints `MISMATCH` on **every** cell.
**Fix:** ship the generator for `table_final_standard.json`, or say *"Table~1 is released as `table_final_standard.json` with per-trial provenance for each cell."*

## MINOR
- **L47 vs L555.** The caption's 37% is the pass@any figure; the 387-trial pool gives Fable 12/33 = **36%**. Pick one and name its pool.
- **L378 / L1082 "456 historical verdicts."** Recomputed: 496 trials re-run, 452 of them on Tier-13 tasks, 687 paths touched including 191 no-change. State the definition.
- **L454.** After L479's three-pool paragraph, "a further 50 attempts (14\% of the total)" is ambiguous (50/354 vs 50/437 = 11%). Say "of the 354 attempted cells."
- **L490–492** is the best new paragraph in the draft and it does cover the resolver's `UNMODIFIED` (vue) exception. Keep it verbatim; it is the only thing making the 387 pool auditable.
