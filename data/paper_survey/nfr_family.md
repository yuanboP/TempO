# Writing-Craft Recon: NFR/Efficiency Benchmark Papers (accepted at COLM/NeurIPS-D&B)

Papers: NoFunEval (COLM'24, arXiv:2401.15963) | Mercury (NeurIPS'24 D&B, arXiv:2402.07844) | EvalPerf/DPE (COLM'24, arXiv:2408.06450).
Note: arXiv:2406.06647 is ENAMEL (ICLR'25), a different paper — do not confuse with EvalPerf.

## 1. NoFunEval — "Funny How Code LMs Falter on Requirements Beyond Functional Correctness"

### Skeleton (COLM 9-page main-body limit; benchmark ~2.5pp, eval results ~3.5pp)
1 Intro | 2 The NoFunEval Benchmark (2.1 NoFunEdit, 2.2 Crafting LM Prompts, 2.3 NoFunClassify, 2.4 HumanEvalClassify)
| 3 Experimental Details | 4 Evaluation Results (4.1 two key takeaways up front; 4.2–4.4 one question-per-subsection,
phrased as questions; 4.5 metric-validity subsection) | 5 Related Work | 6 Conclusions | 7 Reproducibility.
Appendix: dataset summary, prompt templates, per-prompt results, extra classification exps, correctness trade-off, anecdotes.

### Abstract construction (6 sentences)
(1) field-wide gap ("focus almost exclusively on functional correctness"); (2) real-developer motivation + trust;
(3) contribution: benchmark (5 NFR dimensions) + prompting method (CoCo); (4) headline negative finding ("LMs generally
falter... fundamental blindspots in their training setups"); (5) surprise twist (even HumanEval-derived classification is
low → "calling in question the depth of their comprehension"); (6) release statement.

### Scale & small-N justification
NoFunEdit 397 (latency 47, resource 51, runtime-eff 113, maintainability 145, security 41) + NoFunClassify 397 +
HumanEvalClassify 164 = 958 instances. 27 LMs, 9 families, 1B–70B. score@1,20 (20 samples/task).
Justification move: report the big raw pool then the aggressive filter (931 GitHub commits → 98; 1K PIE pairs → 113) and
say the quiet part loud: "to ensure the reliability of the evaluation, we only retained the examples that were strictly
consistent with the non-functional requirements." Small = curated = reliable. Also "5 examples per check... for coverage,
diversity, and economy."

### Metrics
- DiffBLEU: BLEU on the *diff* vs ground-truth edit (not whole file). Used where execution is impractical.
- Average speedup (runtime-eff): over test cases × 25 repeated runs; incorrect-or-slower edits fall back to original code
  (speedup=1) — a built-in floor that doubles as partial credit.
- DiffBLEU × CodeQL (maintainability/security): binary static-analyzer pass weighted by continuous DiffBLEU, explicitly to
  block the "delete offending lines" reward hack.
- Classification: accuracy requiring BOTH answer orderings correct (order-invariance guard).
- score@k,n: generalizes pass@k to continuous metrics; primary number is score@1,20.
- Metric validation as its own subsection (4.5): Pearson r of DiffBLEU vs oracles (0.908 CodeQL-maint, 0.719 CodeQL-sec,
  0.978 execution) — proxy metric legitimized by correlation with ground truth.

### Tables/figures
T1 = the one mega-table: 27 LMs × 5 requirements, min/max across prompts. T2 classification acc. T3 metric-validity
correlations. Fig1 composition + gap-vs-HumanEval bars (the "look how far they fall" figure). Fig2 task+prompt overview.
Appendix: full prompt-heatmap, anecdotal failure (GPT-4 trades correctness for speed).

### Contamination/validity
Honest one-liner: pre-training may include the code, "however, the LMs are unlikely to have seen the prompts constructed
by us paired with the expected code revisions." Ground truth = real commits / manually written references / statistically
verified speedups.

### Explicit-vs-implicit ablation (MOST RELEVANT TO US)
4 prompt ladder: Base (requirement stated at high level) → 1-Shot → CoT → CoCo (explicit legend of coding concepts +
per-instance candidate values, i.e., telling the model *how*). Findings: CoCo best in 99/135 cases; GPT-4 latency
14.2→35.9 (Base→CoCo); 1-shot sometimes *hurts* vs zero-shot (bias hypothesis); CoCo helps instruction-tuned models most.
Framing: "Simply describing the requirement in the prompt often fails" — capability exists, elicitation is the bottleneck.
Whole main table reports min/max over prompts, making prompt-sensitivity itself a headline result.

## 2. Mercury — "A Code Efficiency Benchmark for Code LLMs"

### Skeleton (NeurIPS D&B ~9pp + heavy appendix; appendix carries D&B checklist load)
1 Intro | 2 Mercury Datasets | 3 Code Efficiency Metric | 4 Experiments (4.1 Baselines, 4.2 Functional-correctness
benchmarks, 4.3 Setups, 4.4 Empirical results, 4.5 Failure analysis) | 5 Related Work | 6 Limitations | 7 Conclusion.
Appendix A.1–A.13: nutrition labels, data distribution, sandbox, DPO details, libraries, models, examples, prompts,
hardware-agnostic validation, bootstrap variance, metadata, legal. (D&B: dataset documentation is a scored artifact.)

### Abstract construction (5 sentences)
(1) gap ("neglecting computational efficiency"); (2) first-ness claim + scale ("the first code efficiency benchmark...
1,889 Python tasks" + real-world baselines); (3) named metric one-liner (Beyond = "runtime-percentile-weighted Pass");
(4) quantified headline gap ("65% on Pass, while less than 50% on Beyond"); (5) actionable extra (DPO > SFT baseline).

### Scale & justification
1,889 tasks total but eval on a 256-task difficulty-balanced split (train 1,633 for the DPO story); avg 18.4 historical
solutions/task = the runtime distribution; 10 open models (1.3B–34B); K=5 samples/task; 50 bootstrap runs for variance
(A.11); hardware-agnostic check on 3 CPU tiers (A.10). Justification = 3 explicit filters (≥2 solutions to form a
distribution; restricted data types; deterministic outputs only) — filters framed as validity requirements.

### Metric (Eq. 1)
p_k^n = (max(R^n) − clip(r_k^n, min R^n, max R^n)) / (max R^n − min R^n); Beyond = Σ p_k^n / (N·K).
Percentile-vs-history design: failing any test ⇒ runtime→+∞ ⇒ p=0, so correctness is embedded as a prerequisite, and the
continuous score IS the partial credit. Companion binary Pass; "Gap = Pass − Beyond" column is the paper's thesis in one
number.

### Tables/figures
T1 positioning-vs-prior-benchmarks table (HumanEval/MBPP/APPS vs Mercury feature matrix). T2 Pass, T3 Beyond+Gap,
T4 error breakdown. Fig1 motivating example (121ms vs 5,714ms for identical functionality — one concrete shocking pair).
Fig3 Pass-vs-Beyond scatter before/after DPO. Appendix figs: sandbox pipeline, hardware validation, bootstrap dists.

### Contamination/validity
LLM-generated test-case generators validated against LeetCode OJ (all 24 cases must pass, else manual revision); LSH
dedup of solutions; isolated sandbox (single-thread, 2GB, 30s). Contamination named head-on in Limitations §6
("compromises the precision") + mitigation = open framework for dynamic task imports. Hardware-independence shown
empirically (3 CPU tiers), variance shown via bootstrap.

### Explicit-instruction ablation
None at prompt level (single one-shot template, temp 0.2). The "can it do it if pushed" story is told via training
instead: DPO on fast/slow solution pairs stably improves Beyond for ≥6.7B models; SFT on fastest solution degrades
(catastrophic forgetting). I.e., capability is trainable even when not promptable.

## 3. EvalPerf / DPE — "Evaluating Language Models for Efficient Code Generation"

### Skeleton (COLM 9pp; method §2 is the bulk — this is a methodology-first benchmark paper)
1 Intro | 2 Differential Performance Evaluation (2.1 valid-solution curation, 2.2 SaS input generation, 2.3 task
selection, 2.4 adaptive performance clustering, 2.5 scoring by references) | 3 EvalPerf benchmark | 4 Evaluation
(4.1 evaluating code efficiency, 4.2 **"Evaluating the Evaluation"**) | 5 Related | 6 Conclusion.
Appendix: runtime variation vs scale, measurement/metric discussion, extended results.

### Abstract construction
(1) problem: existing benchmarks unreliable for efficiency (simplistic inputs, no compound metric); (2) DPE framework;
(3) two-phase method summary; (4) artifact: 121 performance-challenging tasks; (5) findings incl. scaling law fails for
efficiency, instruction tuning helps, efficiency-prompting doesn't; (6) meta-validation claim (cross-platform ≤0.4% CV).

### Scale & justification
Filtering cascade stated proudly: 563 → 342 (≥10 valid solutions) → 204 (sufficient computation) → 121 (≥4 perf
clusters). 21 open LLMs (pass@1≥50%) supply solutions; eval = 50 samples/task temp 0.2 (GPT-4T: 10, cost-capped);
DPS over first 10 correct. Small-N defense is *empirical*: Appendix A.1/Fig6 shows short-runtime tasks have 10–20% CV →
only compute-heavy tasks give stable signal → 121 is what survives rigor. "Rigorous & high-standard" > "big."

### Metrics
DPS(s*) = max({0} ∪ {r_i | t̄_i > t̄*}) — cumulative ratio of reference cluster immediately slower than yours; DPS_norm
uses cluster index i/m. References = per-cluster slowest solution from adaptive clustering (split when relative gap
δt̄ > bias + sqrt(w/t̄), bias=20%, w=10k instructions). Profiling = CPU instruction counts via hardware perf counters
(not wall-time) — justified against wall-clock (flaky) and Gem5 (slow). Correctness kept separate (pass@11); pairwise
model comparisons restricted to common passing set to de-confound correctness from efficiency.

### Tables/figures
Fig1 pipeline; Fig2 SaS prompt; Fig3 clustering pseudocode; Fig4–5 pairwise DPS (variants, scaling); Fig6 CV-vs-runtime
(the self-justification figure); Figs7–10 DPS vs pass@k scatters; T2 cross-platform CV ≤0.4% (4 machines from i7 to
Xeon); T3 full model table incl. prompt variants.

### Validity treatment
Has a literal subsection "Evaluating the Evaluation": 4-platform reproducibility test, instruction-count stability,
SaS-vs-EvalPlus input strength (60%→79% sufficient compute; 4.8× more surviving tasks). Contamination per se not
emphasized; validity = measurement science.

### Explicit-instruction ablation (opposite result from NoFunEval!)
Three prompts: instruct / perf-instruct ("write a fast implementation") / perf-CoT (+"think step by step").
Result: explicit efficiency prompting gives ±2–3pp DPS, NOT consistent, and *degrades correctness* 2–5pp pass@11.
Framing: "existing models are still weak in following such instructions, calling for future work." So: NoFunEval says
rich explicit concept-level hints unlock latent ability; EvalPerf says a bare "be efficient" nudge does nothing. The
difference is hint *specificity* — directly exploitable for our implicit-vs-explicit-vs-concept-level ladder.

## Cross-paper acceptance-winning rhetorical moves
1. Gap sentence #1 is always "benchmarks measure functional correctness only" — then plant your flag one step beyond.
2. Named metric with a one-line formula in the abstract (Beyond, DPS, DiffBLEU, score@k,n). Reviewers repeat the name.
3. Small N is sold as a *filtering cascade with numbers* (931→98; 563→121): rigor narrative, never apologize for size.
4. Metric-validity gets its own subsection (NoFunEval §4.5 correlations; EvalPerf §4.2 "Evaluating the Evaluation";
   Mercury A.10/A.11 hardware+bootstrap). Pre-empt the "is your score meaningful" review with data.
5. One quantified headline gap in the abstract (65% vs <50%; classification-accuracy surprise; scaling-law failure).
6. Reward-hacking guards described explicitly (DiffBLEU×CodeQL vs line-deletion; runtime→∞ on test failure; order-
   invariant classification) — shows the authors red-teamed their own benchmark.
7. Prompt-sensitivity reported as a result, not hidden (min/max over prompts in the main table; prompt variants in T3).
8. A single visceral motivating example in Fig1 (121ms vs 5,714ms) beats abstract motivation paragraphs.
9. "Fundamental blindspot in training setups" framing turns low scores into an insight about models, not a gotcha.

## Implicit-vs-explicit playbook for our paper
- Ladder the explicitness like NoFunEval (nothing → generic mention → concept-level hint → worked example) and report the
  full ladder per model; the delta IS the awareness measurement.
- Expect + cite the EvalPerf null: generic "avoid hidden costs" prompts may do nothing (they even hurt correctness) —
  positions our 60-word H3 intervention result (7%→57%) as surpassing the known-null baseline, "fixes perception not
  capability" mirrors NoFunEval's elicitation framing.
- Keep the functional gate and the cost gate separate and de-confounded (EvalPerf common-passing-set trick) — matches our
  hybrid judge/deterministic split.
- Embed correctness as prerequisite inside the continuous cost score (Mercury clip-percentile) if we want one number.
