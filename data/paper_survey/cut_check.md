# Cut check — aaai-v3-7page/main.tex vs aaai/main.tex

Verdict: **yes, three cuts caused damage**, all repairable in <40 words. Line numbers = cut version.

## Part 1 — Damage

### (a) Claims now unsupported
**A1 (worst, structural). L384** "Three further filters matter for interpreting the numbers." Only **two** bolded filters follow (Discriminativeness, Contamination). The long version's third, `\textbf{Ground-truth audit:} an independent audit verified each careful reference...`, was cut without fixing the count. *Repair:* change "Three" → "Two". (Its content survives in P3, L265–266.)

**A2. L583–587** "An independently mined second wave of 15 tasks ... reproduces the effect under partial coverage (22--50\% rot across four model configurations)." 22–50% does not overlap the headline 41–67%, and the sentence that explained why (stricter audit-informed build, no discriminativeness filter, each config attempting only 6–12 of the 15 tasks) was cut. As written a reviewer reads this as a *failed* replication. *Repair:* append "---each configuration attempting 6--12 of the 15 tasks, and the second wave never faced the discriminativeness filter, so lower rates are expected."

**A3. L388–390** "The gate is applied at admission; three headline tasks later crossed it and are kept rather than re-filtered." The justification was cut, so this now reads as unexplained convenience, and "crossed it" is directionally ambiguous. *Repair:* "...; the oracle repair later moved three headline tasks across it. We keep them: re-filtering on post-hoc results makes a benchmark a measure of its own filter."

### (b) Non-sequiturs / dangling references
**B1. `sec:related` now has zero incoming `\ref`s** (verified: the long version's only pointer, at its L139, was cut) and the section was moved behind the ablations. The intro's differentiation claim — L167 "This is what separates the benchmark from the SWE-bench and SWE-Perf families rather than adding to them" — now hangs with nothing to point at. *Repair:* add "(Section~\ref{sec:related})" at L170.

**B2. Header comment L4–5** claims "compact single-column trigger figure instead of the full awareness panel," but **L695–711 still ships the full-width `figure*` `awareness_panel.pdf`**. Either the cut was not executed or the comment is stale. Note also that `fig:awareness`, `tab:ftax` and `tab:stats` are floats never cited from prose (pre-existing, not cut damage, but a copyedit flag).

**B3. L345–348** three blank lines remain where the funnel figure was removed. Cosmetic; delete.

### (c) Numbers stripped of the context needed to read them
**C1 (worst single cut). L407–408** "Two of the five clean tasks are never rotted, so that 38\% rests on two tasks." 5 − 2 = 3, not 2. The bridging clause was cut: the long version read "...are never rotted by anyone **and a third contributes two regressions in 29 trials**, so the 38\% rests on the remaining two." As it stands the paper's own anti-contamination number contains a visible arithmetic error. *Repair:* restore the eleven-word clause verbatim.

**C2. L444** "The headline pool is 268 scored trials" collides with **L473** "358 of them." The long version's "so we name them once" softened the transition; now the two counts sit 30 lines apart with no reconciliation. *Repair:* L444 → "The headline pool is 268 model--tier--task cells drawn from 358 scored trials."

### (d) Hedge removed → overclaim
**D1. L852–854** "Nor is it bought elsewhere: functional correctness rises with it, 20/26 to 22/26 wave-tasks, so **this prompt trades nothing away**." The long version said only "does not trade one property for another." A 2-task move sits *inside the paper's own 3-task noise floor* (L610). *Repair:* "...20/26 to 22/26 wave-tasks; we see no evidence it trades one property for another, though a 2-task move is inside our noise floor."

**D2. L250** "No verdict in this paper is produced by an LLM judge." True, but the removal of the adjacent "we report our own audit of these instruments rather than asserting their validity (Section~\ref{sec:eval-eval})" leaves P3 asserting oracle validity, and the six-disease audit ambushes the reader two subsections later. *Repair:* restore the eight-word forward pointer.

*Good cuts, for the record:* the discarded "the ranking of two models inverts" (it is a tie, not an inversion), the pre-repair-oracle mea culpa in the ablations, and the duplicated Reproducibility paragraph. All three removed liabilities.

## Part 2 — Padding that remains (~450 more words available)

| Lines | Quote (abbrev.) | Replace with |
|---|---|---|
| 642–652 | "Measuring rot establishes the symptom... Fourteen trajectories from the original coding are excluded... **Excluding rather than explaining them is the discipline the audit exists to enforce.**" | Delete the last sentence (self-praise) and "and, like every other number here, is drawn from the repaired-oracle epoch". −40w |
| 748–752 | "Within that majority we separate trajectories with no evidence of connection (F2) from those where reuse is visibly considered... so we describe the distinction and make no quantitative claim about it." | Delete outright — L739–741 says this already, near-verbatim, nine lines earlier. Table 3 shows the split. −50w |
| 183–184, 202–203 | "---a share an independent blind re-coding reproduces exactly"; "a figure a blind second coding reproduces exactly" | The blind-recoding fact appears **five** times (L86, 183, 202, 681/688, 737, 745). Keep abstract + Table 3 + L745. Delete both intro instances. −25w |
| 480–481, 644–645, 1035–1037 | "Every trial is from the repaired epoch..."; "Finally, our own audit changed the oracles mid-project; we repaired, re-adjudicated all 456 historical verdicts, and never mix epochs---an episode we document as a caution for benchmark builders." | Repaired-epoch reassurance appears **seven** times. Keep L377–382 and the Table 2 footnote; delete all three of these. The Limitations one is pure "we discovered our own problem and redid it." −70w |
| 896–905 | Whole "Attribution synthesis" paragraph | Keep only its last sentence ("The deficit is a decision-level prior... not words about the *agent*."). The rest restates §5–§7 immediately before the Conclusion restates them again. −55w |
| 391–393 | "Thirteen tasks is small by construction: we trade quantity for quality, and we spend the resulting budget on depth rather than breadth." | Delete — L1015–1019 (Limitations) makes the identical point with more detail. −25w |
| 595–599 | "Two tasks are rotted by *every* correct solution in the pool and two more are passed unprompted by one or two cells..." | "Two of those four are unlocked by the instruction of Section~\ref{sec:ablations}." The "rotted by every correct solution" fact is "two are always rotted (100\%)" from four lines up. −25w |
| 402 | "Splitting rot by that grading is informative." | Delete. Contentless throat-clearing before the numbers that show it. −6w |
| 502–504 | "A pass@1 leaderboard would report a gap that the efficiency-aware view says is not there. **That is the measurement gap this benchmark exists to close.**" | Keep sentence 1; delete sentence 2 (the intro said it twice). Also L495 "The choice of $w$ is not innocuous, and the cleanest demonstration is a tier-matched pair from one provider under one scaffold." → "$w$ is not innocuous." −25w |
| 1028–1031 | "...and avoid claims that rest on a single cell---**single-trial orderings earlier in this project produced artifacts that larger samples dissolved.**" | "Per-tier cells rest on 10--13 trials, so per-tier orderings are trends, not separated estimates." Third statement of this caveat (also L557, L611–621); the em-dash clause is project narration. −25w |
| 784–787 | "If the mechanism is typically *seen but discounted*, a cheap verbal intervention... should recover much of the gap, while more thinking alone should not. **The next section runs exactly that test.**" | "The next section tests the implication: if the mechanism is seen but discounted, a cheap verbal intervention should recover the gap where more thinking does not." −15w |
| 714–715 | "The taxonomy therefore doubles as an attribution instrument." | Delete; the preceding clause already says it. −10w |
| 1045–1048 | "A third party can re-grade our artifacts, run any new model on the benchmark, and recompute the contamination split, the per-task decomposition, the failure taxonomy, and the intervention ladder with its significance tests exactly from the released verdicts." | "A third party can re-grade the artifacts and recompute every number here except Table~\ref{tab:main} from the released verdicts." Re-lists what the previous sentence just released. −35w |
| 1056–1058 | "...and we do not claim Table~\ref{tab:main} is reproducible from the artifacts." | Delete — L1049 already called it "the exception". −12w |

## Part 3 — As a reviewer

The argument is **sound and it flows**: silent-constraint benchmark → universal rot → trajectory localization (seen-not-used) → the intervention that the localization predicts → declarative control that fails as predicted. The chain is genuinely tight and the noise floor is honestly derived. Two flow defects, both from the cut: Related Work sits behind the ablations with no incoming pointer, so the "why isn't this SWE-Perf" objection goes unanswered for six pages; and the paper's single best finding (five of six flipped tasks were *already correct and merely rotting*) is buried mid-paragraph on p.6.

**Weakest 1 — RQ3, L601–636.** ~340 words, one paragraph, six unsignposted moves. *Rewrite:* split at "The trajectory data suggest why." Para A ends at "...clears it by a factor of two." Para B opens "Why more thinking buys so little is visible in the trajectories." Then compress: "at the lowest tier the median 6.6k-token budget is consumed by the *explicit* constraints and the trajectory ends before the implicit axis is reached: reasoning does not fail on the constraint, it never arrives at it. Consistent with this, failing trials consume *fewer* output tokens than passing ones (14.2k vs 16.3k medians) — correlational, since harder tasks could produce both."

**Weakest 2 — Contamination, L397–426.** ~290 words unbroken, containing three instruments, an arithmetic slip (C1), a "thesis in miniature" aside, and a lower-bound argument already made in P3. It also buries the decisive instrument last. *Rewrite as three short paragraphs, verdict first:* "Contamination is bounded by three instruments, and the decisive one is the post-cutoff control set. [¶] *Control set.* Eleven tasks mined only from commits merged after every model's cutoff... rot replicates at 38% and 44%. [¶] *Closed-book probes.* Six of thirteen upstream fixes are verbatim-recallable... rot is *highest* where recall is possible, so recalling the fix did not translate into using it. [¶] *Overlap audit.* 11 of 81 passing trials reproduce >90% of the upstream fix, but they concentrate on two tasks and spot-checks show in-context mirroring."

**Weakest 3 — cost-envelope results, L834–882.** ~340 words that put the headline (10/13, 9/13) first and the *interpretation* (the flips were already-correct-but-rotted tasks) seventh. *Rewrite, lede first:* "The instruction reaches 10/13 and 9/13 — 73% mean — and the composition of the gain is what matters: six tasks flip to \textsc{Pass(efficient)} and none regresses back; **five of the six were graded \textsc{Fail(regressed)} in *both* baseline waves.** The agent was already implementing these features correctly; only the cost contract was being broken. The instruction does not teach the model to write them, it changes whether the model notices what they cost." Then move the paired test, Holm correction, F-class cross-reference and sibling-variant caveat into a second paragraph headed "Robustness," and the compliance analysis into a third.
