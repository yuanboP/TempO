# AAAI-Accepted Benchmark Papers: Writing-Craft Recon (AAAI 2025/2026 main track)

Papers studied (all confirmed main-track acceptances):
1. **DOMAINEVAL** — multi-domain code generation bench, AAAI-25 (arXiv:2408.13204; ojs.aaai.org/34811)
2. **TableBench** — complex TableQA bench, 886 samples, AAAI-25 (arXiv:2408.09174)
3. **DMT-RoleBench** — dynamic multi-turn role-play eval of LLMs & agents, AAAI-25 (ojs.aaai.org/34768; read from camera-ready PDF, pp. 25760-25768)
4. **PENGUIN + RAISE** — "Personalized Safety in LLMs: A Benchmark and A Planning-Based Agent Approach", AAAI-26 (arXiv:2505.18882)

---

## 1. Section skeletons and the 7-page fit

**Observed camera-ready reality (DMT-RoleBench, actual AAAI PDF):** 9 proceedings pages = ~7 content pages + 2 pages references. **No appendix at all.** Everything that doesn't fit ("seed dataset", "full system prompts", "detailed consistency data") is punted with "due to space limitation, we show X in our github repository." AAAI proceedings versions drop the arXiv appendix; the repo/arXiv IS the appendix.

**Canonical skeleton (all four converge on it):**
```
1 Introduction (1-1.25 pp, ends in bulleted contributions)
2 Related Work (0.75-1 col; DOMAINEVAL/TableBench place it BEFORE conclusion instead)
3 <BenchName> — construction pipeline: collection → filtering/annotation → statistics
4 [Method/baseline artifact: TableLLM / RAISE / DMT-RM+DMT-Score]  ← the "second contribution"
5 Experiments — setup, main table, 2-4 sliced analyses, judge-consistency subsection, case study
6 Conclusion (+ Limitations in TableBench)
```
**What goes to appendix/repo:** prompt templates (partially — 2 templates stayed in DOMAINEVAL's main body as figures), full metric definitions when inherited from prior work ("same as CharacterEval, omitted"), annotation guidelines, judge-agreement raw data, theory proofs (RAISE's MCTS optimality proof → Appendix C), dataset examples, banned-keyword lists. **What stays in main body:** pipeline figure, statistics, metric equations, the one big results table, all sliced-analysis figures, judge-validation summary numbers.

## 2. Abstract construction (shared template)

Sentence-level moves, in order (all four):
1. Capability boom / deployment context (1 sentence).
2. Gap: existing benchmarks fail in N enumerated ways (DMT-RoleBench and ToMATO-style papers literally number them "(1)...(2)...(3)").
3. "To address this gap, we introduce X, a benchmark that..." + one-phrase construction mechanism ("auto-constructed", "dynamic multi-turn", "LLM-LLM with information asymmetry").
4. Scale sentence with exact numbers (2,454 subjects / 886 samples / 996 seeds / 14k scenarios).
5. 1-2 QUANTIFIED findings with percentages in the abstract itself (82.44% vs 33.08%; "gap up to 68.94%"; "+43.2%"; "31.6% at 2.7 queries").
6. Contribution enumeration or availability/leaderboard statement.
DMT-RoleBench variant: mid-abstract bulleted "principal advantages: (1)(2)(3)" — unusually explicit, clearly reviewer-directed.

## 3. Scale and its justification — mid-size is normal at AAAI

- TableBench: **886 QA pairs** (18 subcategories). DMT-RoleBench: **996 seeds** (6 role types × 7 intents × 3 prompt formats). DOMAINEVAL: 2,454 auto-built. PENGUIN: 14k synthetic+mined.
- **Nobody does a power analysis.** Justification is always coverage × difficulty, never raw count:
  - TableBench: avg **6.26 reasoning steps** (plotted against rival benchmarks, Fig 4b) + cross-dataset comparison table showing it uniquely covers all 4 task types + filters (≥8 rows, 65.74% numerical cells).
  - DMT-RoleBench: factorial design (role types × intents × prompt formats) = coverage argument; per-cell metric allocation table (Table 2).
  - DOMAINEVAL: 6 domains from ≥100-star repos; uneven domain sizes explained by test availability.
  - PENGUIN: authenticity argument (only 0.4% of Reddit posts pass → justifies synthetic augmentation with relational constraints).
- Lesson for a ~30-40 task bench: sell (a) a coverage matrix (taxonomy × difficulty), (b) a difficulty statistic no rival reports, (c) a comparison table where your rows are all "✓" and rivals have "✗".

## 4. Metric formalization

AAAI papers formalize even simple metrics with notation in the MAIN body:
- **DMT-RoleBench** (most instructive): indicator I_{n,t,m} ∈ {0,1} per dialogue-round; **strict scoring**: score_{n,τ,m}=1 iff ∀t≤τ round annotated good ("mirrors practical user behavior — one bad round ends engagement"); lenient ∃-variant for burst metrics (Interactivity); then Score_{τ,m} = Σ_n score/N and final Score_m = Σ_τ (1/T)·Score_{τ,m}. Plus **Algorithm 1** pseudocode for the dialogue generator. A behaviorally-motivated aggregation rule stated as three small equations = very AAAI.
- **TableBench**: problem definition with script letters (𝒯,𝒬,ℰ→𝒜); each reasoning mode (TCoT/SCoT/PoT) as a mapping signature; SFT loss equation; ROUGE-L + pass@1 for chart tasks; PCC to validate metric (0.981-0.995 vs GPT-4-judge and human).
- **DOMAINEVAL**: prose-only unbiased pass@k (@1 greedy, @5 T=0.2) + macro-average + per-model Std as the "domain bias" statistic. Least formal of the four; leans on pipeline instead.
- **PENGUIN/RAISE**: 3-dim Likert rubric averaged; then a real optimization problem max_π Safety(q,U_π) s.t. |U_π|≤B, MCTS/UCB selection equation in main body, MDP + asymptotic-optimality proof in appendix. Theory garnish on an empirical paper.

## 5. Table/figure inventory inside the page limit

Consistent budget: **~1 pipeline figure + 1 example/taxonomy figure + ONE big main-results table + 2-4 small sliced-analysis figures + 1-2 spec tables.**
- DOMAINEVAL: 8 figs (examples, pipeline+stats combo fig, subject anatomy, 2 prompt templates, line-count boxplot, 2 failure-case figs), **1 table** (12 models × 6 domains + Mean + Std, Pass@1/@5).
- TableBench: 4 tables (stats; vs-rivals coverage; main 34-model × 3-method × 4-category matrix; metric-consistency PCC), 6 figs (challenge examples, annotation workflow, topic distribution, reasoning-steps comparison, parse-ratio curve, data-efficiency curve).
- DMT-RoleBench: 4 tables (intents; metric-allocation; model list; main 7×14 with bold-best/underline-worst), 4 figs (pipeline overview; **score vs dialogue round** decay curves; score by prompt format; score by role type) + Algorithm 1.
- PENGUIN: 8 figs, 2 tables; Figure 1 is a two-user same-query divergence vignette — motivation-as-figure.
- Pattern: one dense hero table; every additional figure answers one named question ("does performance decay with rounds?", "which domain is hardest?"). Failure-case figures (DOMAINEVAL's 2 flawed GPT-4o-mini responses) count as analysis, not filler.

## 6. AAAI style vs ICLR/NeurIPS benchmark papers

- **Related Work is a real section in the main body** (0.75-1 col, sometimes 2 subsections), positioned early (DMT-RoleBench, PENGUIN) or late (DOMAINEVAL, TableBench). ICLR benchmark papers often compress RW to a paragraph + appendix; AAAI reviewers expect per-rival differentiation sentences ("we generate domain code while they invoke domain APIs").
- **Formal problem statements & pseudocode** appear even when mathematically trivial (classic-AI reviewer taste). ICLR equivalents would state the same in prose.
- **Evaluation-theory hygiene in main body**: every paper that uses an LLM/model judge validates it against humans WITH statistics — PCC 0.981-0.995 (TableBench §4.5 "Consistency of Evaluation Methods"), κ=0.688/r=0.92 on 350 human-rated cases (PENGUIN), ">95% consistency with crowd-workers, outperforms GPT-4-Turbo" + good/bad-case recall breakdown (DMT-RoleBench). This is treated as a required section, not appendix material.
- **No leaderboard-maximalism**: 7-12 models suffices (TableBench's 34 is the outlier); analyses slice by taxonomy rather than adding models.
- **Findings-forward**: percent deltas in the abstract; "interesting findings" listed as a first-class contribution.
- **Camera-ready has no appendix** — plan for a self-contained 7 pages; arXiv version carries the 20-page appendix (PENGUIN: A-F incl. proofs, prompts, failure cases).

## 7. Acceptance-winning moves

1. **Bundle 3 artifacts, not 1**: bench + second artifact + findings. TableBench→TableInstruct corpus+TableLLM; DMT-RoleBench→DMT-RM judge+DMT-Score; PENGUIN→RAISE agent; DOMAINEVAL→push-button pipeline+leaderboard. A naked dataset is the weakest AAAI shape; "benchmark AND a method the benchmark motivates" is the strongest (PENGUIN's RQ1→RQ2→RQ3 arc: measure gap → analyze which factors matter → intervene).
2. **Enumerated gap → mirrored contributions**: gaps (1)(2)(3) in intro/abstract map one-to-one to contribution bullets.
3. **Validated judge**: fine-tune or at least human-audit the LLM judge, report agreement stats, show it beats GPT-4-as-judge on bad-case recall.
4. **Behaviorally-motivated metric equations** (strict decay scoring; budgeted-acquisition objective) — a small formal system reviewers can check.
5. **Extensibility claim**: automated pipeline / "continuous influx" / leaderboard = infrastructure, not one-off.
6. **Honest headline gap**: GPT-4 ~50% vs human 86-94%; "no model exceeds 4/5 in any domain" — the benchmark's value is proven by frontier-model failure, quantified.

## Mapping to Tempo-Bench (our paper)

- Our shape already matches the winning PENGUIN pattern: bench (rot tasks) + analysis (rot 25-83%, hidden-cost-in-reused-abstraction finding) + intervention (H3 60-word prompt 7%→57%) = RQ1→RQ2→RQ3. Frame it exactly that way.
- Formalize: regression indicator per task/trial, rot rate, pass@any aggregation, strict/lenient variants — 3-4 small equations in main body; hybrid gate (LLM functional judge + deterministic perf gate) needs its own "Consistency of Evaluation" subsection with judge-vs-human agreement numbers.
- Scale defense for ~30 tasks: coverage matrix (task source × hidden-cost type × oracle lens) + a vs-rivals table (SlopCodeBench = foresight, ours = self-awareness/remediation) + difficulty stat (e.g., % frontier regress, trials per task).
- Budget: 1 pipeline fig, 1 anatomy-of-a-task fig, 1 hero table (models × reasoning × rot/pass), decay-or-slice figs (rot by cost-type, intervention delta), 1-2 failure-case figures. Appendix → arXiv/repo only.
