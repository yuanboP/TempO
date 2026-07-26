# Skeptical AAAI Review — Validity & Novelty Attacks on `main.tex`

Reviewer persona: LLM-evaluation methodology; default stance "reject unless the
authors survive these." Objections ranked by rejection risk (O1 = most likely to
sink the paper). Line numbers refer to `paper/aaai/main.tex` (505+ line draft).

---

## O1. The headline intervention effect (7% → 57%) is measured under oracles the paper itself declares broken — and the repaired baseline is 53%  [KILLER]

**(a) Offending passages.**
- Abstract (l.73–76): "a sixty-word procedural instruction that makes the cost
  constraint explicit lifts the weakest tier from **7% to 57%** (replicated)"
- §3.3 (l.325–328): "repairing the diseases re-adjudicated 395 historical
  verdicts and **raised one model-tier's measured pass rate from 7% to 53%**;
  all numbers in this paper are from the repaired epoch"
- §7 (l.526–527): "re-run the weakest tier of one variant across two independent
  waves (**pre-repair epoch**; internally consistent)."

**(b) Attack.** The same macro (`\HThreeBase` = 7%) appears in both sentences,
so the "weakest tier" whose baseline the intervention lifts to 57% is the very
tier whose baseline the oracle repair *already* lifts to 53%. On the paper's own
account, ~46 of the 50 percentage points of the headline intervention effect are
attributable to oracle disease, not to the prompt. The abstract and intro
present 7%→57% with no epoch qualifier, directly beside repaired-epoch rot
numbers, while §3.3 states verdicts from different oracle versions "are never
mixed" — yet the abstract mixes them in one sentence. "Internally consistent
within the pre-repair epoch" does not rescue the comparison: the six disease
classes (verdict conflation, over-pinning, thin margins…) plausibly interact
with treatment — an agent that writes budgets and walks the hot path produces
different exception/abstention profiles than an untreated agent, so diseased
oracles need not bias both arms equally. As written, the paper's single most
quotable number is uninterpretable, and its coexistence with the 53% repaired
baseline will be found by any careful reviewer.

**(c) Fix.**
- *Cheapest textual:* qualify every occurrence ("under the pre-repair oracle;
  both arms graded identically; see §3.3"), remove the raw 7%→57% delta from the
  abstract, and report the intervention as within-epoch contrast only. This
  survives but guts the abstract.
- *Real fix (new data, cheap):* re-adjudicate the 30 treated + 15 baseline
  trials under the repaired oracles (re-grading existing artifacts, not
  re-running agents). If the effect survives (e.g., 53% → 80%+), the paper is
  strictly stronger. This is the single highest-ROI experiment before
  submission.

---

## O2. Six of thirteen headline tasks are verbatim-recallable, yet the main table pools them; the control set hints the headline is inflated

**(a) Offending passages.**
- §3.3 (l.334–336): "Closed-book probes … show the upstream fix of **6/13**
  tasks is verbatim-recallable; these are **retained** … but excluded from
  construction claims."
- §3.3 (l.341–345): "the strongest tier passes **5/11**" on the post-cutoff set.
- Table 1: A1 best WSS **0.81** on the headline set.

**(b) Attack.** 46% of the headline tasks are memorization-exposed, and all of
Table 1, the 41–82% rot range, and the RQ1–RQ3 findings pool them. "Excluded
from construction claims" is not a defense when the *empirical* claims (rot
rates, tier scaling, non-monotonicity) are computed over the contaminated
pool. Worse, the paper's own control comparison suggests inflation: the
strongest tier scores WSS 0.81 on the headline set but passes only 5/11 (~45%)
post-cutoff. No rot rate is reported for the control set at all, so the reader
cannot check whether the *central quantity* (rot conditioned on correctness)
replicates on provably-uncontaminated tasks. A memorized upstream fix is
mechanism-reusing by construction — contamination biases rot *downward*, which
the authors could argue makes 41–82% conservative, but they never make that
argument, and it cuts the other way for pass rates and tier orderings.

**(c) Fix.**
- *Cheapest textual:* (i) add one sentence noting the direction-of-bias argument
  (recall of the careful fix can only deflate rot); (ii) report the control-set
  rot rate — the trials exist.
- *Better (existing data, one script):* re-derive Table 1 and the rot range on
  the 7 clean tasks as a robustness row/footnote. If 41–82% holds on the clean
  subset, O2 dies. If it doesn't, the reviewer was right.

---

## O3. Arithmetic does not close between sections — five concrete inconsistencies

**(a/b) The list (each independently damaging; together they signal a rushed
paper):**

1. **P4 task count (l.253–256):** "Of the **13** headline tasks, **eleven**
   grade discrete computation counts, and **one each** grades
   memory-materialization, network requests, render invocations, and guarded
   allocation cost." 11 + 4 = **15 ≠ 13**. (Residue of the pre-exclusion
   15-task set; the two remediation-excluded tasks were evidently subtracted
   from `\Ntasks` but not from this sentence.)
2. **Funnel caption (l.296–298):** "**41** admitted tasks (13 headline, 15
   second wave, 11 post-cutoff control)" — 13+15+11 = **39**. The text (l.312)
   also says "admitted 41 tasks in total: the 13-task headline set…" Same bug:
   41 counts the two excluded tasks, the breakdown doesn't.
3. **Appendix stub (l.617):** "**29-task superset**" matches no combination
   (13+15 = 28; +2 excluded = 30; +11 = 39/41).
4. **C1 row vs. caption (Table 1):** caption says "C1 exposes a **single**
   effort setting," yet the row reports **two** tier columns (Med 0.54, High
   0.54) and a "Best" of **0.55** that matches *neither* listed tier.
5. **§6 opening vs. findings (l.459 vs. l.499):** "For **every** regressed
   trial we ask where…" but only **32** trajectories are coded — against ~100+
   regressed trials implied by 291 trials × 41–82% rot. Either "every" is false
   or the sampling frame is undisclosed (see O5).

**(c) Fix.** All five are textual and fixable tonight: (1) rewrite as "of the
15 admitted headline-wave tasks (13 scored)…" or recount on the 13; (2) change
41→39 or "41 built, 39 scored (2 under instrument remediation)" consistently;
(3) fix or delete the stub; (4) merge C1 into a single column with the
uncontrollable-effort footnote (the provider silently ignores the effort
parameter — say so) and reconcile 0.55; (5) replace "every" with the actual
sampling rule. **These are exactly the checks AAAI reviewers run first; any one
of them found erodes trust in every other number.**

---

## O4. No uncertainty quantification anywhere, and per-cell N=1–2 trials per task — while the paper itself admits single-trial orderings produced artifacts

**(a) Offending passages.**
- Table 1: B1/B2/B3 have **N=26** over 13 tasks × 2 tiers = **one trial per
  task-tier cell**; no intervals, no tests, anywhere in the paper.
- Limitations (l.588–589): "Several per-tier cells rest on 8–24 trials and
  **are reported with intervals**" — no interval appears in any table or figure.
- §5 (l.438–440): "the best observed scaling buys 12 pass-rate points … **and
  then regresses at the maximum tier**; one model is exactly flat."

**(b) Attack.** The non-monotonicity claim (A1: 0.81 at xHigh → 0.62 at Max)
rests on ~13 trials per tier; a two-proportion comparison at that N cannot
distinguish 0.81 from 0.62 at conventional levels. The "exactly flat" model and
the RQ1 tier-trend claim ("regressed share of failures *rises* with reasoning
effort") are similarly untested. The limitations section *promises* intervals
that the paper does not deliver — a self-contradiction a reviewer will quote
verbatim. The authors' own prior (design notes) is that single-sample orderings
were artifacts.

**(c) Fix.** *Textual tonight:* delete "are reported with intervals" or make it
true. *Existing-data, one evening:* task-level bootstrap CIs on every WSS and
rot cell; hedge or drop "regresses at the maximum tier" and "exactly flat"
unless the CIs separate. No new trials needed for honesty; new trials needed
for the non-monotonicity claim to survive as a finding.

---

## O5. The mechanism analysis (72% "seen but not used") rests on n=32, single-LLM coding, no inter-rater reliability, undisclosed sampling — and the appendix that would substantiate it is a TODO

**(a) Offending passages.**
- l.499: "Over 32 coded failing trajectories: F1=9, F2=10, F3=11, F4=2."
- l.494–496: "Ambiguous cases are conservatively down-coded and flagged (**11
  of 32**)"
- l.489: "an LLM coder assigns F2/F3/F4"
- l.622–627: Appendix C "Coding Protocol and Oracle-Disease Audit" —
  `\todo{GT table …; coder prompt; audit procedure **and agreement**; …}`.

**(b) Attack.** Contribution #3 and the abstract's mechanism sentence rest on:
(i) 32 trajectories of an unstated population (which models? which tasks?
random or convenience?); (ii) one LLM coder with no human second coder, no
kappa, and 34% of cases flagged ambiguous; (iii) an "audited" protocol whose
audit lives in an unwritten appendix. Moreover the 72% headline ("the agent had
the evidence and **declined to act** on it") over-attributes F2: F2's criterion
is *absence of any mention* — silence is evidence of failure-to-connect, not of
a decision to decline. Only F3+F4 (13/32 = 41%) support "decision-preference
failure"; F2 supports at most "read but no evidence of connection." The
attribution claim ("model-level decision preference") is therefore roughly
doubled by wording.

**(c) Fix.** *Textual tonight:* state the sampling frame; split the 72% into
"seen but never connected (31%)" vs "considered and rejected/abandoned (41%)";
change "declined to act on it" to "did not act on it." *New data (small):* have
a human dual-code the 32 (it's 32 trajectories — one day) and report agreement;
without this, expect reviewers to discount §6 entirely.

---

## O6. Fully anonymized private models = irreproducible headline result

**(a) Offending passage.** §4 (l.352–353): "seven frontier closed-source models
from three providers (**anonymized per provider terms**)"; Limitations (l.591):
"a public-model arm covers the control set" [only].

**(b) Attack.** No third party can reproduce, extend, or even sanity-check
Table 1: the models are unnamed, several are (per the setup) private previews
with no public baseline, and the only public-model results are on the 11-task
control set — which is also the only uncontaminated set, so the public arm and
the headline claim never intersect. Under the AAAI reproducibility checklist
this fails "sufficient detail to reproduce the main experimental results." The
paper releases trajectories, which helps, but trajectories cannot regenerate
Table 1 for a new model version.

**(c) Fix.** *Textual:* state exactly what is released (trajectories + verdicts
+ oracles let others *re-grade*, if not *re-run*); commit to naming models on
public release if terms allow. *New data:* run 2–3 public open-weights models on
the full headline set — this is the reviewer-expected baseline (see O9) and
fixes two objections at once.

---

## O7. WSS's ½ weight is arbitrary and the paper's justification is rhetorical

**(a) Offending passage.** §4 (l.369–373): "$s(t)=\tfrac12$ for
Fail(regressed) … The half credit **encodes the economics of rot**."

**(b) Attack.** No economics are shown; ½ is a choice. In many production
settings a silent regression is *worse* than a visible failure (it ships), so
w<0 is defensible; elsewhere w≈1. Since Table 1's "Best" column and the model
ordering depend on w, a reviewer will ask for a sensitivity analysis — do
rankings hold at w ∈ {0, 0.25, 0.75}? With rot rates spanning 41–82%, they
plausibly do not (a high-rot high-pass model gains most from w=½).

**(c) Fix.** *Textual/one-script tonight:* footnote a weight-sensitivity check
(rankings at w=0 and w=1 fall out of numbers already in the table: pass rate
and rot); demote WSS to a convenience summary and lead with the (pass rate,
rot rate) pair, which is what Fig. 2 already does. No new data needed.

---

## O8. Universal negatives ("never spontaneous", 22/22) claimed from an instrument that cannot see the reasoning

**(a) Offending passages.**
- Abstract (l.78): "cost-awareness is **never** spontaneous"
- l.516–517: "always triggered by something just read, **never generated
  spontaneously (22/22 aware trajectories)**"
- l.491–493: "reasoning chains are exposed only as **summary titles** on our
  scaffolds … **36% of first awareness signals were in fact found in command
  arguments** rather than any text."

**(b) Attack.** The paper admits its awareness detector reads titles and
command arguments, not the chain of thought — and that over a third of
detections came from the last-resort channel. An agent that reasons about cost
spontaneously mid-chain, without echoing it into a title or command, is
invisible to this instrument; "never spontaneous" is then an artifact of
censoring, not a property of models. n=22 with an unexplained denominator (22
aware out of what? F3+F4=13 of the coded failures; the other 9 are presumably
passing or treated trials, never stated) compounds it. Same for "in 72% … the
agent had read *or even probed*" in the intro — 'probed' describes one F4
exhibit, not the class.

**(c) Fix.** *Textual tonight:* "never" → "in no coded trajectory did awareness
appear without an immediately preceding read of the mechanism or upstream
recall (22/22 detectable-awareness cases)"; define the 22-denominator; add one
sentence conceding hidden-chain censoring. No new data can fully fix this on
closed scaffolds — hedging is the only option, so hedge hard.

---

## O9. Missing baselines: no open models, no human reference cost, no naive-prompt arm in the main table

**(a) Offending passage.** Table 1 (seven anonymous closed models only); §7 runs
the instruction ladder on "the weakest tier of **one variant**" only.

**(b) Attack.** (i) No open-weights model anywhere near the headline set — the
community cannot situate 41–82% rot; is this frontier-specific or universal?
(ii) The claim "explicit hints rescue it" (contribution #2) generalizes from
one model-tier; the cost-envelope result could be idiosyncratic to that
variant. (iii) The "explicit optimization is the wrong probe … our models
largely solve the explicit variants" claim (l.187–188) points to §7, but §7
contains no explicit-optimization-variant numbers — the supporting experiment
is cited but absent. (iv) No trivial baseline like "append 'be efficient'" is
in the *main* results, only in the ablation at the weakest tier.

**(c) Fix.** *Textual tonight:* scope contribution #2 ("on the tier tested");
either add the explicit-variant numbers or delete the forward reference at
l.188. *New data:* one open model × 13 tasks × 2 trials ≈ 26 runs; one
additional model on the cost-envelope arm. Both are small and would materially
harden the paper.

---

## O10. Novelty overclaim: "the first benchmark measuring performance rot"

**(a) Offending passages.** Contribution 1 (l.151): "**the first** benchmark
measuring performance rot with deterministic runtime oracles"; Conclusion
(l.606): "makes this failure objectively measurable **for the first time**."

**(b) Attack.** SWE-Perf, GSO, FormulaCode, PERFOPT-Bench all measure runtime
performance of model-written patches with deterministic harnesses; FormulaCode
explicitly measures regressions. The genuinely novel element is the
*performance-silent condition* (and the regressed-conditioned-on-correct
verdict), i.e., a prompting/protocol delta on an existing measurement
paradigm plus a mining pipeline. A hostile reviewer writes: "the contribution
is an ablation of SWE-Perf's prompt." The related-work paragraph actually
contains the right argument (silent condition changes the *object of study*)
— but the contribution bullet claims priority on the wrong noun ("measuring
performance"), inviting the cheap counter. Also: LiveCodeBench, GSO,
FormulaCode, PERFOPT-Bench, SlopCodeBench, Failure-as-a-Process are all
name-dropped **without citations** (only swebench/sweperf/robunfr/archcode/
llm-perceive-time are cited) — an instant credibility hit.

**(c) Fix.** *Textual tonight:* "first benchmark of **silent** performance
regression during performance-unaware feature work" (priority on the condition,
not the measurement); add the missing \citep entries. No new data needed.

---

## O11. Thirteen tasks, and n=1 per non-compute cost dimension, cannot carry the "broader class of implicit constraints" claim

**(a) Offending passages.** P4 (l.251–256): "the oracles instantiate several
distinct implicit non-functional constraints … rather than a single
idiosyncratic metric" — with **one task each** for memory, network, render, and
allocation; Discussion (l.570–576): "plausibly governs other non-functional
constraints (thread-safety…, memory…, API stability)."

**(b) Attack.** Generalization across cost dimensions rests on n=1 per
dimension (and per O3-1, even the counts are wrong). Thirteen tasks total, five
languages, with 6/13 contamination-exposed (O2), is thin for the strength of
the universality language ("the phenomenon is universal", "every model rots").
The quality-funnel defense ("quality is bought by attrition") justifies small
N but does not license population-level claims; the discriminativeness filter
(l.331–333: tasks solved by nearly all models are excluded) additionally
*mechanically inflates* measured rot — the benchmark is selected to be failed,
so 41–82% is an upper-bound on the filtered distribution, not an estimate of
rot in the wild. This selection effect is nowhere acknowledged.

**(c) Fix.** *Textual tonight:* add the selection-effect caveat explicitly
("rot rates are conditional on tasks that defeat at least one model; they do
not estimate base rates in unfiltered feature work"); soften "universal" to
"universal across evaluated models on this set"; scope the P4 claim to
"compute-dominant with existence proofs in three further dimensions." *New
data:* fold the graduated 15-task wave into the headline analysis (it exists —
appendix says it "graduated" all gates) to nearly double N.

---

## O12. The submission's evidentiary appendices are literal TODOs

**(a) Offending passages.** l.616–629: Appendix B "Full Task Roster" —
`\todo{…}`; Appendix C "Coding Protocol and Oracle-Disease Audit" — `\todo{…}`;
Appendix D "Contamination Probe" — `\todo{protocol + results}`.

**(b) Attack.** The body defers its most contested evidence to appendices that
do not exist: the per-task roster (needed to audit O2/O11), the coder prompt
and agreement (needed for O5), the six-disease definitions and incidence
(needed for O1), and the contamination protocol (needed for O2). At AAAI a
reviewer treats a promised-but-absent appendix as absent evidence. This alone
converts several hedgeable objections above into unanswerable ones.

**(c) Fix.** All content reportedly exists in project artifacts
(`data/r3_validation.json`, `ctrl26_review.json`, coding tables, closed-book
results). Writing the appendices is hours of editorial work, no new
experiments. Non-negotiable before submission.

---

## Summary verdict (as this reviewer)

Score: **4 (borderline reject)** as-is. The phenomenon is real and interesting,
the mining pipeline is serious, and the mechanism taxonomy is a genuine
contribution-shape. But O1 (epoch-confounded headline intervention), O2
(contaminated main table with a control set that is never analyzed for the
central quantity), and O3 (arithmetic that fails to close) are the kind of
findings that flip a whole review negative. O1 requires re-grading data; O2
partially, O3/O4-promise/O5-wording/O7/O8/O10/O11 are fixable tonight with
text and one-evening scripts; O12 is editorial but mandatory.

**Tonight-fixable (text/scripts on existing data):** O3, O5 (wording+sampling
frame), O7, O8, O10, O11, O4 (delete the false intervals promise; CIs from
existing trials), O12 (write the appendices).
**Need new data/re-grading:** O1 (re-adjudicate intervention trials under
repaired oracles — highest priority), O2 (clean-subset Table 1 + control-set
rot rate — likely computable from existing artifacts), O5 (human second coder),
O6/O9 (open-model runs).
