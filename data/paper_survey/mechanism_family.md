# Writing-craft recon: benchmark + failure-mechanism papers (for our F1-F4 section)

Three accepted papers that pair an eval with trajectory-level mechanism analysis.
Sources: arXiv:2607.09510 (html), arXiv:2505.23671 v3 / NeurIPS'25 (html), PMLR v267 zhang25cq PDF (ICML'25 Spotlight).

---

## Paper 1 — "Failure as a Process: An Anatomy of CLI Coding Agent Trajectories" (arXiv:2607.09510)

Large-scale empirical study: 3,843 trajectories (7 models x 3 scaffolds on Terminal-Bench) filtered to
1,794 valid ones (~63k steps), manually annotated; 14 numbered findings.

**1. Mechanism-section structure.** Not open coding — a pre-defined structured schema. Three primary
categories (Epistemic / Competence / Environment) with 9 fine-grained error types (Table II: type,
plain-language one-line definition, % of decisive errors). The load-bearing invention is a
*three-timestamp decomposition* of every failed trajectory: t_err (decisive error onset), t_lock
(lock-in, recovery no longer possible), t_obs (failure becomes observable). Findings organized by RQ:
RQ1 error occurrence (F1-3), RQ2 root causes (F5-6), RQ3 recovery (F7-12), RQ4 cross-system (F13-14).
**2. Reliability.** Hybrid pipeline: Claude Opus 4.6 drafts a structured annotation *with supporting
evidence*, then two independent human annotators review the full trajectory, verify the evidence, and
finalize every label. Disagreements resolved by discussion. Reported: Cohen's kappa 0.78-0.94 across
label types; kappa=0.83 for root causes; weighted kappa>=0.94 for the three timepoints. Codebook
released with dataset.
**3. Case studies.** Figures 5-6: one representative trajectory per key phenomenon, annotated with
step numbers ("at step 2 the agent runs a cd that silently fails; lock-in occurs at step 6"), narrative
semantic interpretation rather than raw terminal dumps. Case study = timeline + interpretation.
**4. Feedback into main claim.** Each boxed finding ends with an *Implication* sentence pointing at a
design fix. Headline synthesis: "the dominant failure mode is not producing incorrect commands, but
committing to incorrect beliefs" — false premises = 30.7% of decisive errors; failures start early
(median t_err = step 7) and "remain hidden until recovery is no longer possible" (the "observability
lag"). The taxonomy % table is what licenses the abstract-level claim.
**5. Rhetoric.** (a) Coin precise micro-vocabulary (t_err/t_lock/t_obs, "observability lag", "silent
failure", "lock-in") then reuse it relentlessly. (b) Position against prior work with one contrast:
they treat "failure as a static outcome," we treat it as a process (Table I checkmark matrix marking
"Failure as Process" as unique). (c) Bold one-sentence finding boxes ("**Finding 1: Decisive errors
occur surprisingly early, with a median onset of just 7 execution steps.**") — skimmable spine.

## Paper 2 — GSO: Software Optimization Benchmark (arXiv:2505.23671, NeurIPS 2025)

**1. Structure.** Section 5 "Qualitative Analysis of Agent Behavior", five subsections each a named
behavior: 5.1 Agents Struggle with Low-Level Code Changes, 5.2 Agents Favor Lazy Optimizations,
5.3 Agents Mismanage Compute, 5.4 Agents Misdiagnose Optimizations, 5.5 Analyzing Model Successes.
Rolled up into 3 high-level categories (Fig 7): Localization / Mismanage Compute / Avoid Complexity,
with per-model distribution bar charts. Note the closing subsection on *successes* — analysis reads as
diagnostic, not dismissive.
**2. Reliability.** Weakest of the three: pilot manual review informed the schema, then a hierarchical
two-tier LLM (o4-mini) classifier with "strict guidelines" did final coding (Appendix I). No kappa, no
human validation of the LLM layer, sampling unclear. Got into NeurIPS anyway — but partly because a
*deterministic* complement carries weight: Fig 8 heatmap of file extensions modified (o4-mini avoids
C/C++ edits ~40% of the time) and Table split "Python-only tasks 21.4% Opt@10 vs non-Python 4.0%".
Behavioral claims backed by measurable artifacts, taxonomy backed by LLM coding.
**3. Case studies.** Vivid and concrete: inline monospaced snippets of *illegitimate* agent patches
("bizarre overrides in __init__.py", a _fast_strftime monkey-patch); direct agent quotes as evidence
of misdiagnosis ("numpy's string operations are already highly optimized, stick with original");
narrative agent-vs-expert contrast (agent adds "fast path", human "completely redesigned the buffering
system").
**4. Feedback into main claim.** Qualitative section explains the <5% headline: failures are
systematic, not noise — lazy strategies + localization failure + language avoidance ⇒ the gap to
expert developers is capability-shaped. Explore-heavy vs exploit-heavy model dichotomy converted into
"promising research direction" (hybrid strengths).
**5. Rhetoric.** Memorable pejorative naming ("lazy optimizations", "spurious compiler-flag
twiddling"); every failure subsection headed by a verb-phrase claim ("Agents Favor Lazy
Optimizations") so the section TOC *is* the taxonomy; ends on successes to preempt "so agents are just
bad?" reviews.

## Paper 3 — "Which Agent Causes Task Failures and When?" Who&When (ICML 2025 Spotlight, arXiv:2505.00212)

**1. Structure.** Formalize first, annotate second. Sec 2 gives a *counterfactual* definition of a
decisive error: (i,t) is decisive iff replacing agent i's action at step t with a corrected action
flips Z(tau) from fail to success (Eq 3-5); principal cause = earliest decisive pair (i*, t*). Sec 3
= dataset (127 systems, algorithm-generated + hand-crafted Magnetic-One; each instance = query +
full failure log + failure-responsible agent + decisive error step + plain-language reason). Sec 4 =
"Can LLMs help identify When and Which agent causes task failures?" with 7 boxed findings.
**2. Reliability — the gold standard here.** Sec 3.2 "Decisive Error Annotation": 3 human AI-agent
experts (anonymized IDs), standardized guideline in Appendix F, three rounds: Round I independent
annotation + self-flagged confidence; Round II collaborative consensus on uncertain items — explicitly
"we do not simply follow the principle of majority rule; we aim to ensure that everyone is persuaded";
Round III cross-validation, each expert audits another's annotations against the guideline, re-annotate
until consensus. Then Fig 2 *quantifies the annotation process itself*: (a) labor cost 30.9/30.2/23.2
human-hours per annotator, (b) 15-30% uncertain-annotation rates, (c) inter-annotator disagreement
heatmap. Twist: annotation difficulty is presented as *evidence for the paper's motivation* (manual
attribution is costly ⇒ automate it).
**3. Case studies.** Lighter than the other two: full annotated instance example in Appendix C;
main text relies on aggregate figures (Fig 5 boxplots of |predicted − human step|, Fig 6 histograms of
predicted vs ground-truth responsible agent). Metrics designed in layers: Agent-Level Accuracy,
Step-Level Accuracy, Step-Level with Tolerance ±k (Table 2 sweeps ±1..±5).
**4. Feedback into main claim.** Table 1 puts a *Random baseline row first*, so "below random" is
visually undeniable (all-at-once step-level 3.51 vs random 4.16); headline "53.5% agent / 14.2% step"
+ "even o1 and DeepSeek R1 fail to achieve practical usability" turns a negative result into the
contribution: the task is hard, hence the dataset matters.
**5. Rhetoric.** (a) Declare a "new research area: automated failure attribution" in bold in the
abstract. (b) Epigraph-style authority: "evaluation is not an end in itself, but a means to
improvement" (Scriven 1991). (c) Boxed Findings 1-7, each one sentence + mechanism gloss (e.g. the
"space-in-the-needle" long-context explanation). (d) Honest-cost framing throughout (token costs in
Table 3) buys credibility for the LLM-judge results.

---

## Cross-paper pattern (the accepted-paper template)

1. **Order:** formal definition / schema → annotation protocol → distribution table+figure → 1-2
   deep case studies → boxed findings each with an implication → limitations of the coding itself.
2. **Reliability ladder actually used:** deterministic measurable layer (file-touch stats, timing,
   language splits) > human multi-round consensus with kappa or disagreement stats > audited-LLM
   drafts verified by humans > raw LLM coding (GSO shows raw LLM coding passes only when a
   deterministic layer carries the headline claims).
3. **Case-study grammar:** step-numbered timeline + one verbatim agent quote or patch snippet +
   one interpretive sentence naming the failure mode. Quotes are chosen to be self-indicting.
4. **Findings as spine:** numbered, boxed, bold, one sentence, skimmable in 90 seconds; each maps to
   exactly one figure/table and one implication.
5. **Name everything:** a failure mode without a two-word name doesn't survive review or citation.
6. **Preempt "so what":** each taxonomy % is tied back to the headline benchmark number ("this is WHY
   pass rate is X"), and the section ends with either successes (GSO) or design implications (FaaP).
