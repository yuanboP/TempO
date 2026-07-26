# Review Round 3 — hostile AAAI final check (main.tex, aaai-v3-7page)

Previously-fixed items not re-reported. Line numbers = main.tex.

## A. Blocking: Section 5 is on the WRONG ORACLE EPOCH
**A1 (fatal, L336-339 vs L568-705).** Paper asserts "All numbers here are from the repaired
epoch, epochs are never mixed." `appendix_forensics/INDEX.json` (mtime Jul-24 01:27, pre-repair)
records `cement-file-log` medium=FAIL(regressed), xhigh=FAIL(correctness), max=FAIL(regressed)
and `celery` medium=FAIL(regressed). The repaired roster gives cement-file-log **P=26 R=0 C=0**
(zero failures) and celery **R=0**. `f_taxonomy.json` codes those four non-existent failures.
So the 32-trajectory frame, Table 2, the 72/77/78% headline, κ=0.51/0.67, and Fig. 3's 45
trajectories all rest on verdicts the audit overturned. Worst: the "self-authored tests are
ratchets" exhibit (L698-705) is *entirely* cement-file-log — post-repair, every trial on that
task passes. That exhibit no longer exists. Re-code against repaired verdicts, or state that
Section 5 is pre-repair and forfeit the "never mix epochs" claim.

## B. Numbers that do not reconcile
**B1 (L503-507, wrong).** "in every model--tier cell ... between 57% and 100% of all failures
are functionally correct." False: Luna-ultra = 1/(1+6) = **14%**; Opus4.8-medium = 4/8 = **50%**.
True range **14%–100%**. And it contradicts Fig. 2's own caption (L491-493), which describes
that same Luna-ultra cell. Two passages, incompatible.
**B2 (L433).** "0.91 vs. 0.87": A2 = 57/63 = 0.9048 → **0.90**, exactly what Figure 1 prints
("A2 0.90"). Text and figure disagree on one quantity.
**B3 (L779-783).** "the six span all four failure modes: four were F2/F3/F4 ... but one was an
F1." 4+1=5, not 6. Medium-tier codes for the six flips (jinja F1, crystal F2, lodash F2, redis
F2, vue F3, shapely F4) are **five F2/F3/F4 + one F1**. "four" → "five".
**B4 (L797-799).** "6 of the 15 residual failures failing *with* correct budgets."
`h3_compliance.json`: 15 trials, 9 pass, **6 fail, all 6 (100%) wrote compliant budgets**. As
written it reads as 40% and undersells the paper's own point. → "all six residual failures."
**B5 (pool mismatch).** Headline pool = **304** (Table 1 sums exactly). `appendix_roster.tex`
sums to **399**. The per-task decomposition (L519-523) and the contamination split (L355-357:
49/36/57%) reproduce *only* from the 399 pool — I verified all three to the digit. Nothing says
these use a larger pool; if the extra 95 trials include intervention arms, the contamination
numbers are contaminated by treatment. Name the pool or restate on 304.
**B6 (unverifiable).** 6.6k/18.1k/27k/11.0k/13.5k token medians appear in no released artifact.
Nearest (`_tier_sweep.json`, headline tasks only) gives medium 2.4k → max 13.2k and pass 7.7k vs
fail 4.6k — right direction, ~2× off in level. Release the derivation.
**B7 (verified correct, no action).** Every Table 1 cell/WSS/rot/N=304; all 16 Fig. 1 endpoints;
0.69–0.92 and 0.17–0.50; 49 vs 10%; 41/82%; the 0%/100% decomposition (15–31, 25 and 34, seven
between); 6/2/5 grading; 72→77%; κ=0.507/0.668; 66/88% agreement; all ladder counts; 19-vs-7
wave-tasks; p=0.0078→Holm 0.023, 0.0156→0.031, 0.25; 22 detectable, median 30%, 36% command,
baseline blind 10/15 at 19%; five cost dimensions 8+2+1+1+1=13. All reconcile.

## C. Argument does not follow
**C1 (highest-leverage after A1).** The paper's rhetorical spine is a cross-scaffold comparison
it forbids elsewhere. L156-157 ("The model with the highest functional-correctness score in our
pool has the lowest efficiency-aware score"), L889 ("the model that rots most ... ranks first
under pass@1"), and Fig. 1's caption ("The steepest line belongs to the model that looks *best*
under functional correctness alone") are all C1-vs-A/B: different provider, different scaffold.
L410-412 and L466-467 say rankings are never compared across scaffolds. The Fig. 1 caption
self-contradicts within two sentences — it disowns vertical comparisons, then makes one. The
within-scaffold A2/A1 inversion (L430-436) is the honest version; promote it, demote C1.
**C2 (L340-344 vs roster).** "tasks solved efficiently by nearly all models are excluded," and
the gate at L288-290 formally requires ∃m with a non-PASS verdict. `cement-file-log` is
**26 P / 0 R / 0 C** — no model fails it. It violates the paper's own admission criterion.
celery (31/0/4) and sphinx (33/1/2) are near-misses. 3 of 13 headline tasks are
non-discriminative on the graded axis.
**C3 (L841-842).** Related Work: "once the constraint is stated, pass rates more than double."
The 27→73% arm is the cost-envelope, which L759 insists "names no task, no mechanism, and no
metric" — it does not state the constraint. Meanwhile `o1_wave_verdicts.json` holds a real
explicit-hint arm (`terra-med-hinted`, 7/13) the paper never reports. Cite the right arm and
explain omitting the directly relevant one.
**C4 (L536-549).** "At the lowest tier the budget is consumed by the *explicit* functional
constraints ... the trajectory ends before the implicit axis is ever considered." No evidence
cited; a causal story asserted as observation. The one datum offered (failing trials use fewer
tokens) is correlational and equally consistent with the reverse.
**C5 (L916-918).** "A third party can ... check every number in this paper." The Section 5 frame
is 15 first-wave tasks including `okhttp-alpn` and `pixijs-justify-spaces` (the two frozen ones);
the release list (L911) is 11+13+15 = 39 and excludes them. The 72% is not checkable.
**C6 (L355-360).** "36% on the five fully clean tasks" is carried by two tasks: three of the five
clean tasks have zero rot and composer has zero correct solutions. The clean-subset replication
is n=2 tasks. State it — it is the thinnest number doing the most anti-contamination work.

## D. Verdict on the new material
- **Figure 1** — all numbers correct; clearest asset in the paper. Keep; rewrite the last caption
  sentence into a slope-only claim ("every line falls by 0.3–0.75") to kill C1.
- **"Rot is universal / structured across tasks"** — correct, necessary (pre-empts "your 41–82%
  is diffuse noise"), helps. But it exposes C2 and silently uses the 399 pool (B5).
- **Per-task 0%/100% decomposition** — correct; strongest new paragraph.
- **Verbatim intervention prompt** — correct (~61 words), necessary, highest reuse value. Keep.
- **Flip-composition paragraph** — correct (5 of 6 rotted in both baseline waves, none reversed);
  the paper's decisive claim. Keep.
- **"Six flips span all four failure modes"** — arithmetically broken (B3), n=6, and it
  cross-references pre-repair codings against post-repair verdicts (A1). This paragraph *hurts*:
  a minor nuance bought with a visible error and an epoch mix. Cut, or one sentence with 5/1.

## E. Would it survive review?
Score **5/10 (weak reject, recoverable to 7)**. The benchmark, Table 1, Fig. 1, and the
intervention are publication-grade and I verified them exhaustively. But A1 is the kind of
finding that, once a reviewer runs the same three-line check I ran, ends the discussion — a
paper whose central methodological virtue is "we audited our graders and never mix epochs"
cannot have its mechanism section built on pre-audit verdicts, least of all with a marquee
exhibit drawn from a task that now passes 26/26. B1 and C2 are individually fatal to a hostile
reviewer's trust because both are self-contradictions inside the paper, checkable in seconds.
**Highest-leverage change:** re-derive Section 5's frame from the repaired verdicts (or state
its epoch and drop the cement-file-log exhibit). Everything else on this list is an afternoon.
