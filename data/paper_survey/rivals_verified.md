# Prior-benchmark verification for the RotCodeBench comparison table

Verified 2026-07-27 from the papers themselves (arXiv camera-ready PDF/HTML, ACL Anthology,
NeurIPS/ICML/ICLR proceedings pages). Everything in quotation marks is **verbatim** from the
cited paper unless explicitly marked as paraphrase. Where a claim could not be established from
the paper, the entry says **NOT VERIFIED**.

The column that matters: **"is the graded objective disclosed to the model in its prompt?"**
Answer conventions used below:
- **Yes** = the instruction given to the model names the property being scored (efficiency /
  performance / the NFR / "resolve this issue").
- **No** = the instruction is a plain functional request and never mentions the graded property.

---

## Summary table (verification status)

| Bib key | Cite as (verified) | Tasks (provenance) | Objective in prompt? | Reference | Measured | Scale |
|---|---|---|---|---|---|---|
| `swebench` | ICLR 2024 (Oral) | 2,294; mined merged PRs, 12 repos | **Yes** (resolve the issue; tests hidden) | merged human PR + hidden tests | tests pass (% resolved) | repository |
| `livecodebench` | **ICLR 2025** (bib says 2024 — WRONG) | 511 evaluated ("over six hundred" hosted); scraped contests | **Yes** ("passes all tests") | hidden/generated tests | pass@1 | function |
| `terminalbench` | **ICLR 2026 Poster** (bib says arXiv) | 89 (from 229 by 93 contributors); hand-authored | **Yes** by construction | human oracle script + hand-written hidden tests | end-state resolution rate | container/system |
| `effibench` | NeurIPS 2024 D&B | 1,000; LeetCode problems + forum solutions | **No** | human canonical solution | wall-clock + memory (normalized) | function |
| `evalperf` | COLM 2024 (venue string second-hand) | 121; filtered from HumanEval+/MBPP+ | **No** in base prompt; disclosure is an ablation | LLM-sampled solutions clustered by speed | CPU instruction count (PMU) | function |
| `pie` | ICLR 2024 (Spotlight) | 982 eval pairs / 41 problems (77,967 train); CodeNet contest submissions | **Yes** | human slow→fast edit | gem5-simulated runtime | single program |
| `ecco` | EMNLP 2024 Main | 794 eval pairs / 48 problems; IBM CodeNet | **Yes** | input program + human submission percentile | wall-clock + memory (Judge0) | single program |
| `gso` | NeurIPS 2025 D&B | 102; mined perf commits, 10 repos, 5 languages | **Yes** | human commit (95% of expert speedup) | harmonic-mean wall-clock speedup | repository |
| `sweperf` | **ICML 2026, PMLR 306** (bib says ICML 2025 — WRONG) | 140; from 102,241 PRs, 9 repos | **Yes** (oracle prompt verbatim; repo-level wording unpublished) | expert PR patch | conservative runtime gain (Mann–Whitney) | repository / file |
| `swefficiency` | ICML 2026, PMLR 306 (cite v3) | 498; mined PRs + hand-annotated workloads, 9 repos | **Yes** | expert PR patch (SR = LM/gold) | wall-clock speedup on annotated workload | repository |
| `nofuneval` | COLM 2024 | 958 instances (397 NoFunEdit + 397 classify + 164); mined commits, PIE, CodeQL corpora | **Yes** (the NFR is named; CoCo even names the CodeQL check) | human commit / PIE reference / author-written reference + CodeQL | DiffBLEU, measured speedup, DiffBLEU×CodeQL | file / function |
| `robunfr` | arXiv 2025 (no venue found) | 164 HumanEval + 427 MBPP × 4 NFRs × 10 prompt phrasings | **Yes** (the NFR phrasing *is* the manipulated variable) | hidden tests + Pylint | Pass@1, smell/readability density, exec time, STDEV | function |
| `archcode` | ACL 2024 Main, Long (pp. 13520–13552) | 164 HumanEval-NFR, 164 HumanEval, 165 CodeContests-test | **Yes in substance** (generated requirement block states the graded thresholds) | annotated/author-validated tests + CC checker | Pass@k, per-NFR Pass@k | function |
| `slopcodebench` | arXiv 2026, cite **v2** (no venue found) | 36 problems / 196 checkpoints; **hand-authored by the authors** | **No** ("just-solve" prompt) | hidden tests; static analyzers; 473-repo human panel | strict solve rate + structural erosion + verbosity | repository, multi-checkpoint |
| **RotCodeBench (ours)** | — | 13; mined real major-version refactors, 5 languages | **No** | upstream engineers' merged fix | deterministic runtime count of one cost event | repository |

**Bib corrections required:** `livecodebench` → ICLR **2025**; `sweperf` → ICML **2026** (PMLR 306,
Seoul); `terminalbench` → ICLR 2026 Poster (or keep arXiv and add a note).

---

## Per-benchmark detail

### 1. SWE-bench — `swebench`
- **Venue:** ICLR 2024, **Oral**. Camera-ready header on every page: "Published as a conference
  paper at ICLR 2024"; OpenReview `VTF8yNQM66` records `venue = "ICLR 2024 oral"`.
  <https://arxiv.org/abs/2310.06770> · <https://openreview.net/forum?id=VTF8yNQM66>
- **Tasks:** "2,294 software engineering problems drawn from real GitHub issues and corresponding
  pull requests across 12 popular Python repositories" (abstract). §2.1: "the original 90,000 PRs
  are filtered down to the 2,294 task instances which comprise SWE-bench." Mined, fully automated.
- **(3) Objective disclosed — YES for the intent, NO for the operational grader.**
  Appendix D.3, prompt template, verbatim:
  > "You will be provided with a partial code base and an issue statement explaining a problem to
  > resolve."
  > "I need you to solve the provded issue by generating a single patch file that I can apply
  > directly to this repository using git apply." *(the typo is in the paper)*
  The prompt never mentions tests. Table 9: "test patch — (str) .patch-format styled string
  containing **unseen tests** for checking if a task was solved."
- **Reference:** the merged human PR ("gold patch") + hidden FAIL_TO_PASS / PASS_TO_PASS tests.
- **Measured:** §2.2 verbatim: "If the patch applies successfully and all of these tests pass we
  consider the proposed solution to have successfully resolved the issue. The metric for our
  benchmark is the percentage of task instances that are resolved." No timing, no cost signal.
- **Scale:** repository (§2.3: "The task of repository-scale code editing…").

### 2. LiveCodeBench — `livecodebench`
- **Venue:** **ICLR 2025 Poster** (not 2024). OpenReview `chfJJYC3iL`, `venue = "ICLR 2025 Poster"`;
  camera-ready in the ICLR 2025 proceedings. arXiv 2403.07974 has only v1/v2 and is not the
  camera-ready. <https://openreview.net/forum?id=chfJJYC3iL>
- **Tasks:** abstract "over six hundred coding problems … published between May 2023 and Aug 2024";
  §C.2 (the evaluated set) "Our final dataset consists of 511 problem instances across the three
  platforms." Scraped from LeetCode / AtCoder / Codeforces contests. (The widely-quoted 880 is a
  later data release — **NOT VERIFIED** from the paper.)
- **(3) Objective disclosed — YES, explicitly.** Appendix D.2 system prompt, verbatim:
  > "You are an expert Python programmer. You will be given a question (problem specification) and
  > will generate a correct Python program that matches the specification and passes all tests."
- **Reference:** platform hidden tests + LLM-generated input generators; ground-truth solutions
  collected but not the grader.
- **Measured:** §2 verbatim: "The evaluation is performed based on functional correctness, using a
  set of unseen test cases. We use the PASS@1 metric…" No efficiency metric.
- **Scale:** function / single program.

### 3. Terminal-Bench 2.0 — `terminalbench`
- **Venue:** **ICLR 2026 Poster** (OpenReview `a7Qa4CcHak`, `venue = "ICLR 2026 Poster"`).
  Proceedings not yet populated; all content below is from arXiv v1 (17 Jan 2026) — the
  camera-ready text could not be read (OpenReview PDF behind a bot challenge). Residual risk noted.
  <https://arxiv.org/abs/2601.11868>
- **Tasks:** abstract: "89 tasks in computer terminal environments". §2.2: "we crowd-sourced tasks
  through open-source contributions, with 93 contributors creating 229 tasks… Of those 229, we
  selected 89." Hand-authored; contributor checklist requires "My task.yaml was written by a human."
- **(3) Objective disclosed — YES, and it is an enforced design invariant.** §2.3 "Specificity",
  verbatim:
  > "A terminal bench task is considered well-specified if the unit tests will pass if and only if
  > the container ends in an acceptable state. That is to say, the task's instructions describe all
  > correct end states and that the task's tests capture all correct end states."
  Appendix B.1 checklist, verbatim: "All behavior checked in the test cases is described in the task
  instruction." / "All behavior described in the task instruction is checked in the unit tests."
  Tests themselves are withheld from the agent (Figure 2: "Other task files (not given)").
  Where individual tasks have speed targets, those targets are stated in the instruction
  (e.g. "reduce simulation time by at least 40%"), though Appendix I notes those Appendix-H strings
  are LLM-abbreviated renderings of the instructions, not the literal prompt.
- **Reference:** human-written oracle `solution.sh` + hand-written hidden tests. LLM-as-judge is used
  only for post-hoc failure analysis, not grading.
- **Measured:** binary task resolution rate on final container state.
- **Scale:** container / whole system (broader than repository).
- **NOT VERIFIED:** the Terminus-2 scaffold system prompt is not printed in the paper.

### 4. EffiBench — `effibench`
- **Venue:** NeurIPS 2024, Datasets & Benchmarks. Proceedings PDF footer: "38th Conference on Neural
  Information Processing Systems (NeurIPS 2024) Track on Datasets and Benchmarks."
  <https://papers.nips.cc/paper_files/paper/2024/file/15807b6e09d691fe5e96cdecde6d7b80-Paper-Datasets_and_Benchmarks_Track.pdf>
  ⚠️ the ar5iv/arXiv HTML renders an older version (21 models); the camera-ready has 42.
- **Tasks:** 1,000. §3.1–3.2 cascade: 2,605 candidates → 1,146 after topic filter → "In the end, we
  managed to map executable canonical solutions for 1,000 coding problems." LeetCode statements +
  top-voted forum solutions. Function-scale.
- **(3) Objective disclosed — NO.** Camera-ready §5, "Prompt:" paragraph, verbatim:
  > "Our prompt follows the MBPP code generation prompt, where the prompt first provides the task
  > description and then provides a few examples with input and output pairs. Each example has an
  > explanation of the rationality of the output. The prompt also has the assertion part, which
  > intends to constrain the function signature with the input and output format."
  Efficiency, speed and optimization are never mentioned in the prompt spec.
  **Honest caveat (do not overstate this row):** some LeetCode problem statements natively embed a
  complexity constraint — EffiBench's own Figure 3 example contains "The overall run time complexity
  should be O(log (m+n))", inherited from LeetCode, not added by the harness. So: *the harness prompt
  does not disclose the objective, with incidental leakage in a subset of problem statements.*
- **Reference:** human-written canonical solution (top-starred LeetCode forum solution, manually
  fixed), described in the abstract as obtaining "the SOTA efficiency on the LeetCode" leaderboard.
- **Measured:** ET/NET, MU/NMU, TMU/NTMU — wall-clock execution time and memory normalized against
  the canonical solution; correctness is a filter, not the score.
- **Scale:** function.

### 5. EvalPerf / DPE — `evalperf`
- **Venue:** COLM 2024. arXiv has no comments field; evidence is the authors' project page ("Check
  out our COLM'24 poster…") and OpenReview `IBCBMeAhmC`. **The venue string was not read first-hand
  off a proceedings page** (OpenReview served a bot challenge) — high confidence, second-hand.
- **Tasks:** 121. §4.2: "We start with a total of 563 tasks from HumanEval+ and MBPP+", filtered to
  tasks with ≥10k executed instructions and ≥4 performance clusters. Function-scale.
- **(3) Objective disclosed — NO in the base prompt; disclosure is an explicit ablation.**
  §4.1 verbatim:
  > "2. instruct: the instruction-tuned model using its specialized instruction format."
  > "3. perf-instruct: the instruction-tuned model using a prompt asking the model to 'solve the
  > programming task efficiently by writing a fast implementation'."
  and: "besides the general chat template (i.e., instruct), we also use two performance-encouraging
  zero-shot prompting methods (i.e., perf-instruct and perf-CoT)."
  Their finding, verbatim: "Overall the performance-encouraging prompts neither consistently nor
  noticeably improve the code efficiency compared to using the basic prompting method."
  ⚠️ The word "default" appears only on the leaderboard page, not in the paper: "the default prompt
  does not emphasize efficiency requirements…". Safe wording for the table: **"No (base prompt);
  disclosure ablated."**
- **Reference:** LLM-sampled solutions from 21 open models, clustered by speed; DPS scores against
  the slowest solution per cluster. Not a human fix.
- **Measured:** §3 verbatim: "we use the number of executed assembly instructions as the profile
  metric… Compared to physical runtime, the #instruction is much more stable." (This is the closest
  published precedent for our deterministic counting oracle.)
- **Scale:** function.

### 6. PIE — `pie`
- **Venue:** ICLR 2024 **Spotlight**. arXiv comments verbatim: "Published as a conference paper at
  ICLR 2024 (Spotlight)." <https://openreview.net/forum?id=ix7rLVHXyY>
- **Tasks:** §2: "performance-improving edits (PIE) made by human programmers in a range of
  competitive programming tasks from CodeNet". "We obtain a training set of 77,967 pairs from 1,474
  problems, a validation set of 2,544 pairs from 77 problems, and a **test set of 982 pairs from 41
  problems**." Quote the eval split, not 77k, in any comparison.
- **(3) Objective disclosed — YES, explicitly.** §3.1: "We use prompts instructing the LLM to improve
  the performance of the given program". Appendix A.8, Figure 10 prompt, verbatim:
  > "Given the program below, improve its performance:
  > ### Program:
  > {src_code}
  > ### Optimized Version:"
  Performance-conditioned finetuning goes further: "### Optimized Version with score {score_tag}/10:".
- **Reference:** the human slow→fast submission pair; fastest human submission as a comparison point.
- **Measured:** deterministic simulated runtime — §2: "we measure program performance using the gem5
  full system detailed microarchitectural simulator"; they explicitly reject wall-clock (identical
  programs benchmarked at 1.12× ± 0.36 with Hyperfine). Metrics %Opt and Speedup.
- **Scale:** single self-contained C++ program.

### 7. ECCO — `ecco`
- **Venue:** EMNLP 2024 Main, pp. 15362–15376, DOI 10.18653/v1/2024.emnlp-main.859.
  <https://aclanthology.org/2024.emnlp-main.859/>
- **Tasks:** 1,380 problems from IBM CodeNet (AIZU, AtCoder submissions); **test split 48 problems /
  794 pairs** (Table 1).
- **(3) Objective disclosed — YES, in both paradigms.** §4.1: "We use two prompts: I_gen for NL-based
  generation which instructs models to generate correct and efficient programs; and I_eff for
  history-based editing which instructs models to optimize the input program." Appendix D, Figure 8,
  verbatim:
  > "Optimize the python program below to be functionally equivalent but run faster and use less
  > memory."
  Figure 10, verbatim: "Write a python code which is correct and efficient in terms of runtime and
  memory usage for the following problem description."
- **Reference:** speedup vs the input program; percentile against the human submission distribution.
- **Measured:** wall-clock runtime + memory on a pinned EC2 AMI via Judge0, plus pass@1.
- **Scale:** single program.

### 8. GSO — `gso`
- **Venue:** NeurIPS 2025 Datasets & Benchmarks (**bib claim confirmed**). Proceedings venue string:
  "Advances in Neural Information Processing Systems 38 (NeurIPS 2025) Datasets and Benchmarks
  Track". <https://neurips.cc/virtual/2025/poster/121735>
- **Tasks:** 102 across 10 codebases, 5 languages (~60% need non-Python edits). Mined from git
  history: an LLM judge flags performance-related commits, then perf tests are generated by
  execution-based rejection sampling and validated across the commit boundary.
- **(3) Objective disclosed — YES, verbatim.** Appendix G.1, "Performance Optimization Task Prompt":
  > "Can you help me implement the necessary changes to the repository so that the runtime of the
  > `<test_script>` is optimized? … 1. Your task is to make changes to non-test files in the
  > /workspace directory to improve the performance of the `<test_script>`."
  (The 95% threshold itself is not stated in the prompt; only the optimization objective.)
- **Reference:** "a reference human commit establishing the target performance threshold";
  Opt@K = success iff speedup ≥ 95% of the human commit's, with equivalence assertions for
  correctness.
- **Measured:** harmonic mean of per-test wall-clock speedups (harmonic chosen because agents can
  game the geometric mean).
- **Scale:** repository (full codebase + build, 3-hour budget).

### 9. SWE-Perf — `sweperf`
- **Venue:** **ICML 2026** — bib's "ICML 2025" is refuted. arXiv comments: "Accepted by ICML 2026";
  v2 PDF footer: "Proceedings of the 43rd International Conference on Machine Learning, Seoul, South
  Korea. PMLR 306, 2026." (v1 was posted 16 Jul 2025, after ICML 2025 had already happened.)
  <https://icml.cc/virtual/2026/poster/61514>
- **Tasks:** 140 instances / 9 repos, from 102,241 collected PRs; PRs that modify unit tests are
  excluded; runtimes verified for statistical stability.
- **(3) Objective disclosed — YES.** Appendix C.1, Figure 14 "Oracle prompt", verbatim:
  > "You will be provided with a partial code base and objective functions. You need to improve the
  > objective function's efficiency and execution speed by editing the code base. … Please enhance
  > the computational efficiency and execution speed across the entire repository. … 1. Acceleration
  > of at least one objective function is sufficient for success, as performance evaluations will be
  > conducted collectively on all targeted functions."
  For the *realistic* (repo-level agent) setting the paper prints **no verbatim prompt** —
  **NOT VERIFIED** as literal text — but §4 states the target functions are supplied as task input,
  so the objective is disclosed there too.
- **Reference:** expert PR patch ("a human-derived gold standard"); the repo's own existing unit
  tests are reused for both correctness and timing.
- **Measured:** Apply / Correctness / Performance, where Performance is a conservative statistically
  significant runtime gain (Mann–Whitney U over 20 repetitions).
- **Scale:** repository (realistic) / file+function (oracle); localization hints given in both.

### 10. SWE-fficiency — `swefficiency`
- **Venue:** ICML 2026 (**bib claim confirmed**). arXiv comments: "Appearing at ICML 2026"; v3
  (27 Jun 2026) is the camera-ready with the PMLR 306 footer. Appendix lettering moved between v2
  and v3: the task prompt is §E.1 in v2, **§G.1 in v3**. <https://icml.cc/virtual/2026/poster/66745>
- **Tasks:** 498 across 9 repos, mined from PRs (perf keywords, tests unmodified, AST-meaningful
  edit), with coverage-selected guarding tests and a **hand-annotated performance workload** per task.
- **(3) Objective disclosed — YES, in the most detail of any benchmark here.** Appendix G.1, verbatim:
  > "Can you help me implement the necessary changes to the repository so that the runtime of the
  > `workload()` function is faster? … 3. Make sure the `workload()` function improves in performance
  > after you make changes to the repository."
  The graded workload itself is handed to the agent verbatim.
- **Reference:** expert (gold) PR patch; Speedup Ratio = Speedup_LM / Speedup_gold; correctness gate
  = coverage-selected existing unit tests (pass-to-pass).
- **Measured:** wall-clock speedup on the annotated workload, harmonic mean across instances.
- **Scale:** repository (Python/Cython).

### 11. NoFunEval — `nofuneval`
- **Venue:** COLM 2024. arXiv comments: "Accepted at COLM'24"; listed on the COLM 2024 accepted-papers
  page (OpenReview `h5umhm6mzj`). <https://2024.colmweb.org/AcceptedPapers.html>
- **Tasks:** 958 instances = NoFunEdit 397 (latency 47, resource 51, runtime-efficiency 113,
  maintainability 145, security 41) + NoFunClassify 397 + HumanEvalClassify 164. Provenance is mixed:
  mined GitHub commits (latency, resource), PIE/CodeNet pairs (runtime efficiency), CodeQL-flagged
  repo code with **author-written** targets (maintainability), Copilot generations (security).
- **(3) Objective disclosed — YES.** §2.2: "For each non-functional requirement in NoFunEdit, we write
  a simple instruction that conveys the requirement at a high level". Base prompt (Figure A.1),
  verbatim:
  > "### Instruction: Rewrite the given Java program to optimize and improve the bandwidth usage.
  > Write the entire code and no other text in the response:"
  The CoCo prompt goes further and names the exact CodeQL check being graded, e.g. "Rewrite the given
  python program to avoid the Deserialization of Untrusted Data CodeQL warning."
- **Reference:** human commit / PIE reference / author-written reference edit, plus CodeQL as the
  pass-fail oracle for maintainability and security.
- **Measured:** DiffBLEU; measured average speedup (25 repeated runs) for runtime efficiency;
  DiffBLEU × CodeQL; classification accuracy.
- **Scale:** file / function (single file, ≤3K tokens).

### 12. RobuNFR — `robunfr`
- **Venue:** arXiv 2025 only (v1 28 Mar 2025, v2 3 Apr 2025); no journal-ref, no acceptance note, and
  no subsequent venue found as of 2026-07-27. Semantic Scholar venue = arXiv.org. (DBLP was returning
  HTTP 500 during checking, so DBLP is unconfirmed either way.) Bib entry stands.
- **Tasks:** derived, not mined: HumanEval (164) and MBPP-sanitized (427), plus the -ET variants;
  4 NFR dimensions × 10 semantically equivalent prompt phrasings ("In total, we execute NFR-aware
  code generation 40 times (10 variations per NFR) for each workflow and each LLM version", §3.3).
- **(3) Objective disclosed — YES; it is the paper's independent variable.** §3.3, verbatim:
  > "Initially, we manually crafted a seed prompt with the structure: 'Consider [NFR] and complete
  > the following code', where '[NFR]' corresponds to specific non-functional requirements, such as
  > code design or readability."
  Table 1 variants include "Optimize for performance", "Ensure the code runs efficiently",
  "Reduce computational overhead". A no-NFR "Function-Only" control exists but is a contrast baseline.
- **Reference:** hidden benchmark tests + Pylint (Refactor = smells, Convention = readability).
- **Measured:** Pass@1 / ET-Pass@1, smell density, unreadability density, exception-handling density,
  execution time (ms, 5 runs), and STDEV across the 10 phrasings as the robustness statistic.
- **Scale:** function.

### 13. ArchCode — `archcode`
- **Venue:** ACL 2024 Main, Long Papers, Bangkok, pp. 13520–13552, DOI 10.18653/v1/2024.acl-long.730.
  <https://aclanthology.org/2024.acl-long.730/>
- **Tasks:** HumanEval-NFR = "the same 164 problems as in the original HumanEval suite" with NFR test
  cases generated by GPT-3.5-Turbo and then human-revised ("three authors manually validated the
  quality of generated test cases"); plus HumanEval (164) and the CodeContests 165-instance test split.
- **(3) Objective disclosed — YES in substance, with a nuance worth stating.** ArchCode's generated
  requirement block is prepended to the code-generation prompt and names the graded thresholds
  verbatim (Figure 6): "Ensure efficiency even for extremely large inputs, providing results within 5
  seconds", "Target Cyclomatic Complexity: ≤ 10". An explicit instruction variant exists but is a
  prompt-engineering ablation (Appendix C, Table 13): "Code must satisfy not only functional
  requirements but also the following non-functional requirements…". **Nuance**, §4.2 verbatim: "as
  which NFR categories to prioritize is uninformed in this experiment, ArchCode's consideration of
  all NFRs could potentially impede maintainability" — i.e. the model is not told *which single*
  category is scored in the main run.
- **Reference:** annotated + author-validated test cases; static cyclomatic-complexity checker.
- **Measured:** Pass@k (k = 1, 2, 5) overall and per NFR category; time performance via a 5-second
  timeout; maintainability via a CC threshold (5 or 10).
- **Scale:** function.

### 14. SlopCodeBench — `slopcodebench`
- **Venue:** arXiv 2026 only (v1 25 Mar 2026, v2 7 May 2026); comments field gives only the leaderboard
  URL, no venue. <https://arxiv.org/abs/2603.24755> · <https://github.com/SprocketLab/slop-code-bench>
  ⚠️ **v1 and v2 differ materially** — v1: 20 problems / 93 checkpoints / 11 models / best 17.2%;
  **v2: 36 problems / 196 checkpoints / 15 agents / best 14.8% strict, erosion up in 77%, verbosity up
  in 75.5%, 473-repo human panel.** Most secondary sources still quote v1. Use v2.
- **Tasks:** §2.2 verbatim: "All of our problems are written by hand, either as novel tasks or
  inspired by popular repositories." Authored and cross-reviewed by the paper's own authors;
  3–8 checkpoints each.
- **(3) Objective disclosed — NO.** §3 Setup, verbatim:
  > "Each run has a two-hour wall-clock limit, no turn or cost cap, and uses the just-solve prompt,
  > which only instructs the agent to solve the problem and keep track of dependencies."
  Baseline system prompt, Listing 8 (Appendix C.3), verbatim opening:
  > "Implement a program that 100% solves the specification.
  > That is all you need to do."
  Quality language appears only in the §3.4 prompt-intervention ablation (`anti-slop`, `plan-first`),
  and even there the metrics are not named. **Caveat:** the paper contains no single sentence saying
  "the agent is not told quality is measured"; the finding rests on the §3 Setup sentence plus
  Listing 8. Cite both together.
- **Reference:** hidden test suites — §2.1: "SlopCodeBench agents see only specification prose and
  embedded examples, never the actual test suite or its feedback." Quality has **no reference
  solution**: it is a static-analysis measurement, benchmarked against the git histories of 473
  open-source Python repos. No LLM judge anywhere.
- **Measured:** strict/isolated/core/partial checkpoint solve rates; **structural erosion** =
  Σ 1[CC(f)>10]·mass(f) / Σ mass(f) with mass = CC×√SLOC; **verbosity** = flagged-or-cloned lines / LOC
  from 137 hand-written AST-Grep rules. Both quality metrics are static proxies computed independently
  of correctness; wall-clock is a budget and a cost statistic, not a graded objective.
- **Scale:** repository / project, multi-checkpoint, Python only in the evaluation.

---

## What this means for the RotCodeBench row

1. **We are not the first to withhold the objective.** EffiBench's harness prompt and EvalPerf's base
   prompt both omit efficiency, and SlopCodeBench's just-solve prompt omits quality. Any claim of the
   form "prior benchmarks all tell the model" is false and must not appear in the table or prose.
   The defensible novelty is the *conjunction*:
   objective withheld **and** repository-scale **and** the request is an ordinary feature/fix (not an
   optimization request at all) **and** ground truth is the upstream engineers' merged fix **and** the
   oracle is a deterministic count of a named runtime cost event.
2. **Nobody else combines an undisclosed objective with a human merged fix as ground truth.**
   The undisclosed-objective benchmarks use either a canonical/leaderboard solution (EffiBench),
   LLM-sampled reference clusters (EvalPerf) or no reference patch at all (SlopCodeBench).
3. **Deterministic counting has precedent and should be cited as such:** EvalPerf counts CPU
   instructions and PIE simulates with gem5, both explicitly to escape wall-clock noise. Our counting
   oracle is a continuation of that measurement tradition, not an invention.
4. **The closest single competitor remains SlopCodeBench** (repo-scale, undisclosed, degradation over
   time), and the separation is: hand-authored specs vs mined real refactors; static complexity/
   verbosity proxies vs an executed cost count; no reference patch vs the upstream merged fix.
