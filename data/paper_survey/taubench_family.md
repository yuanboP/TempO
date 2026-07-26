# Writing-craft recon: 3 accepted mid-size agent-benchmark papers
Sources: arXiv 2406.12045v1 (τ-bench, ICLR 2025), 2412.14161v3 (TheAgentCompany), 2601.11868 (Terminal-Bench 2.0 / Harbor). Compiled 2026-07-26.

## 1. τ-bench (Sierra; ICLR 2025)

### Skeleton (8pp main body + refs + appendix; NeurIPS-style preprint)
- "1 Introduction" (~1p) / "2 Related Work" (~1p; 3 named paragraphs: "Benchmarks for language agents and tool use", "Task-oriented dialogue", "User simulation with LMs")
- "3 τ-bench: A benchmark for Tool-Agent-User Interaction" (~1.5p) — POMDP formalization (S,A,O,T,R,U); paragraphs: Databases and APIs / Domain policy / User simulation / Task instances / Reward / "Pass^k metric"
- "4 Benchmark Construction" (~1.5p) — "Stage I: Manual design of database schema, APIs, and policies", "Stage II: Automatic data generation with LMs", "Stage III: Manual task annotation and validation with agent runs"; "4.1 Domains"; "4.2 Key Characteristics" (Realistic dialogue and tool use / Open-ended and diverse tasks / Faithful rule-based evaluation / Modular extension)
- "5 Experiments" (~2.5p): "5.1 Main results" (Model comparison / Method comparison / Agent consistency via pass^k / Cost analysis), "5.2 Research challenge analysis" (Failure breakdown + "Failure 1/2/3" named paragraphs)
- "6 Discussion" (~1p): "Directions for improvement", "Challenges for agents"

### Abstract construction (7 sentences)
1 Gap ("Existing benchmarks do not test... interaction with human users or ability to follow domain-specific rules") → 2 Artifact ("We propose τ-bench...") → 3 Eval mechanism ("efficient and faithful evaluation... compares the database state... with the annotated goal state") → 4 Named metric ("We also propose a new metric (pass^k)") → 5 Headline numbers ("even state-of-the-art... gpt-4o succeed on <50%... pass^8 < 25% in retail") → 6 Call to action ("findings point to the need for methods that...").

### Scale & small-N justification
- 165 tasks total (τ-retail 115, τ-airline 50); 12 models (OpenAI/Anthropic/Google/Mistral/Llama-3-70B); "at least 3 trials per task" for main table, >40 gpt-4o-turbo trials/task during validation; ≤30 actions/episode; temp 0 agent, 1.0 user.
- Explicit justification (Sec 4.2, quote): "Importantly, we trade off quantity for quality — as §5 shows, running a small set of high-quality tasks for multiple trials (with pass^k metric) can reliably reveal rich insights into different models, methods, and research challenges." Also: "we trade off slow, careful task annotation for fast, faithful evaluation."

### Metrics
- Reward: r = r_action × r_output ∈ {0,1} (final DB state identical to unique GT DB + required substrings in agent responses). Explicitly binary; no partial credit; acknowledges r=1 "necessary but not sufficient".
- pass^k = E_task[C(c,k)/C(n,k)]; pass@k = 1 − E_task[C(n−c,k)/C(n,k)] — unbiased estimators printed as displayed formulas. Default headline = pass^1 = pass@1 = E[c/n].

### Main table & figures
- Table 1: dataset stats (databases/API tools/tasks per domain). Table 2 (main): rows = 12 models grouped by vendor with rules, cols = retail | airline | avg pass^1; best bolded; no error bars; footnote on weighting. Table 3: ablation "pass^1 scores degrade when the domain policy is not provided" (61.2→56.8 style arrows).
- Figures: Fig1 setup diagram + example trajectory (a/b panels); Fig2 four component snippets (JSON DB, Python API, policy md, task instance); Fig3 grouped bars pass^1 by method (FC/ReAct/Act); Fig4 pass^k vs pass@k curves over k (the signature plot); Fig5 donut of 36 failure trajectories into 4 classes; Fig6 bars: tasks with more DB writes are harder.
- Cost given in prose, not table: "$0.38 / $0.23 per task" agent/user; "one trial per task costs around 200 dollars"; 95.9%/4.1% input-vs-output split.

### Validity treatment
No contamination section (novel synthetic data ≈ immune). Instead validity-of-simulation: Stage III iterates user instructions until "we are certain no ambiguities exist"; Discussion candidly lists simulator flaws (typos, user lacking domain knowledge, LM memorization) then flips them: "one can also argue that this is indicative of the real world where users have a wide range of skill sets... the onus is on the agents." Admits "implicit bias during the task curation process since we use the gpt-4-turbo FC agent to tune the user's system prompt."

### Rhetorical moves that sold it
1. A named, formalized metric (pass^k) turning small task count into a feature: reliability-under-repetition is the finding ("61% → <25% at pass^8").
2. POMDP formalization + "database-state comparison" = objective reward story that pre-empts "LLM-judge is noisy" reviews.
3. Named failure taxonomy ("Failure 1: Wrong argument...", "Failure 2: Incorrect decision-making...", "Failure 3: Partial resolution of compound requests") + one causal ablation (remove policy → Table 3) that proves the benchmark measures rule-following, not tool luck.

## 2. TheAgentCompany (CMU et al., 2025)

### Skeleton (~11pp main + appendices A–J)
"1 Introduction" → "2 Benchmark Desiderata and Comparison to Other Benchmarks" (desiderata table vs prior work) → "3 TheAgentCompany Environment Setup" → "4 Task Structure" ("4.1 Evaluation Metrics", "4.2 Workflow") → "5 Task Creation" ("5.1 Choosing Task Categories", "5.2 Choosing Tasks", "5.3 Manual Task Curation") → "6 Baseline Agents" → "7 Experimental Results" ("7.1 Result Overview", "7.2 Analysis", "7.3 Common Agent Failures") → "8 Implications and Future Directions". Appendices: agent comparison, construction, example tasks, LLM-as-Judge, LLM-as-Colleagues, environment details.

### Abstract construction
1 Big-picture hook (we do work on computers; AI may automate it) → 2 stakes/policy relevance (measuring automation of real work) → 3 Artifact (self-contained simulated software company: web, code, coworker chat) → 4 Headline number ("the most competitive agent can complete 30% of tasks autonomously") → 5 Nuanced finding (simple tasks automatable, long-horizon not) — ends on interpretation, not hype.

### Scale & justification
175 tasks; 12 LLM backbones (API + open-weight) × 2 scaffolds (OpenHands, OWL-RolePlay); single run per model-task (no repetition claimed). Justification = economic grounding: task categories chosen from US Dept of Labor O*NET 29.1 by employment × median salary ("aggregate value"); "approximately 3,000 person-hours" of curation by 20 contributors; explicit caveat "in no cases have we covered an extensive list of all the tasks...".

### Metrics — partial credit via checkpoints
- Checkpoints per task, 3 types (Action Completion / Data Accuracy / Collaboration).
- S_full = 1 iff all checkpoints pass, else 0.
- S_partial = 0.5·(Result/Total) + 0.5·S_full  (Result = points awarded, Total = max points) — deliberately weights full completion so partial credit can never exceed 50% without finishing.
- Efficiency: #steps (LLM calls) and $ cost = prompt_tokens×price + completion_tokens×price.

### Main table & figures
Table 1 columns: scaffold | model | Success% | Score% | Steps | Cost($). Top rows: Gemini-2.5-Pro 30.3%/39.3%/27.2/$4.2; Claude-3.7 26.3%/36.4%; GPT-4o 8.6%. No CIs. Figures: Fig1 benchmark overview diagram; Fig2 bars by platform (GitLab/RocketChat/OwnCloud/Plane) and by job category; Fig3 example-task workflow diagram; Fig4 agent architecture. Appendix tables: benchmark-comparison matrix, per-platform and per-category breakdowns.

### Validity treatment
Self-hosted open-source stack (reproducible, no live-web drift ⇒ contamination story implicit). LLM-as-Judge only on 51/175 tasks (29%), scoped to "simple information extraction", each evaluator reviewed by 3–5 contributors + CI. LLM-colleague sim audited ("only one trajectory with an issue" among 41 tasks). Limitations §8 admits: auto-evaluable tasks skew simple; no creative tasks; only 2 scaffolds; no human baseline ("due to resource limitations"); introspection-based task design may diverge from real enterprises.

### Rhetorical moves
1. Economic grounding (O*NET occupations × salary) reframes 175 tasks as a sample of the labor market — reviewers judge coverage logic, not raw N.
2. Desiderata-vs-prior-benchmarks comparison table early (Sec 2) that positions every prior benchmark as missing a column TheAgentCompany has.
3. Checkpoint partial credit + cost column = a leaderboard that stays informative even when success rates are near zero.

## 3. Terminal-Bench 2.0 / Harbor (Merrill et al., 85 authors, 2026)

### Skeleton (~10-12pp main + appendices A–I)
"1 Introduction" → "2 Terminal-Bench" ("2.1 Task Formulation", "2.2 Dataset Construction", "2.3 Verification", "2.4 Composition") → "3 Experimental Setup" ("3.1 Terminus 2", "3.2 Agents", "3.3 Models", "3.4 Harbor") → "4 Results" ("4.1 Cost and Model Performance", "4.2 Model Performance Over Time", "4.3 Predicted vs. Empirical Difficulty", "4.4 Trajectory-Level Error Analysis", "4.5 Command-Level Error Analysis") → "5 Limitations" → "6 Related Work" → "7 Conclusion". Appendices: detailed results, quality control, taxonomy.

### Abstract construction
1 Forward-looking hook (agents may soon complete valuable long-horizon tasks) → 2 Gap (benchmarks "either do not measure real-world tasks or are not sufficiently difficult") → 3 Artifact ("carefully curated hard benchmark composed of 89 tasks... each task features a unique environment, human-written solution, and comprehensive tests") → 4 Headline number ("Frontier models and agents score less than 65%") → 5 Contribution beyond scores (error analysis to identify improvement areas).

### Scale & small-N justification
89 tasks selected from 229 crowd-sourced contributions (93 OSS contributors); 16 frontier models × 6 agents (Claude Code, Codex CLI, Gemini CLI, OpenHands, Mini-SWE-Agent, Terminus 2); ≥5 runs per model-agent pair, 32,155 total trials. Justification = curation funnel: "we selected 89... based on the author's difficulty assessment and quality assessment by three experienced human reviewers"; "approximately three hours of combined reviewer attention" per task; difficulty distribution reported (48.6% expert <1h; 71.6% junior 1–24h); category cap (no category >50%).

### Metrics
Resolution rate ± 95% CI (headline). Three named task-quality criteria: "Specificity" (tests pass iff acceptable state), "Solvability" (oracle passes all tests), "Integrity" (no shortcuts unavailable in real deployment). Empirical difficulty bands: Easy ≥66.7% of frontier models solve via Terminus 2, Medium 33.3–66.7%, Hard <33.3%; Pearson r=0.436 human-predicted vs empirical. Annotation rigor quantified: 93% Cohen's-κ calibration, 90% agreement vs 120 human labels (error taxonomy), 92.4% majority-vote agreement (command failures).

### Main table & figures
Table 2 (appendix; main text uses figures): model | agent | resolution% ±95%CI | input tokens | output tokens. Top: GPT-5.2+Codex CLI 62.9%±3.0. Figures: Fig1 headline bar chart w/ error bars; Fig2 task-anatomy diagram (instruction/Dockerfile/tests/oracle); Fig3 audit-process timeline; Fig4 category distribution; Fig5 cost-performance Pareto frontier (log-x); Fig6 performance vs model release date; Fig7 predicted-vs-empirical difficulty heatmap; Fig8 failure-mode grouped bars (Execution/Coherence/Verification); Fig9 command-failure taxonomy donut; appendix grids per task.

### Contamination/validity — the paper's centerpiece
Big-Bench canary string in all tasks; Dockerfile leakage checks (tests/solutions not visible); git history stripped "to prevent agents viewing future state"; an "adversarial exploit agent" run against tasks to find reward hacks; tests check final container state not command transcripts; two-phase human review (contributor + post-merge audit); LLM-assisted checks for coverage/typos. Limitations admit possible saturation "within next year" and internet-access nondeterminism.

### Rhetorical moves
1. Verification as first-class contribution: named criteria (Specificity/Solvability/Integrity) + audit timeline figure + adversarial exploit agent — quality process is itself a section, disarming "only 89 tasks" objections.
2. Statistical overkill for a small N: ≥5 trials, 32k total runs, CIs on every number, κ for every annotation — small benchmark, big evidence.
3. Two analysis layers beyond the leaderboard (trajectory-level and command-level error taxonomies) + cost Pareto + difficulty-calibration heatmap — the paper reads as a measurement study, not a scoreboard.

## Cross-paper patterns (for our 15-task hidden-cost benchmark)
- All three: gap-sentence abstract opener; one headline number with a model name; a named metric or named quality criteria; a failure taxonomy section; cost reported (prose, column, or Pareto fig); candid limitations that pre-empt reviewer objections and reframe weaknesses as realism.
- Small-N defenses observed: (a) quality-over-quantity + repeated trials + reliability metric (τ-bench, 50-task airline split); (b) economic/coverage sampling logic (TAC); (c) curation-funnel + per-task audit-hours + CIs from ≥5 runs (Terminal-Bench). Our 15 tasks should combine (a) and (c): report trials-per-task, pass@any/pass^k-style consistency, the mining funnel (candidates→graduated), and per-task GT-audit effort.
- None uses partial credit except TAC's checkpoint scheme; binary + repetition (τ-bench) is the cleaner accepted path when outcomes are objectively checkable.
