# Related Work — Performance / Efficiency Evaluation of Code LLMs and Agents

Survey for **RotCodeBench**. Every entry below was verified by fetching the arXiv `/abs` page, the ACL Anthology page, or the ACM/IEEE proceedings record. Nothing here is reconstructed from memory.

**Already in `paper/refs.bib` (not re-found):** `swebench`, `sweperf`, `gso`, `formulacode`, `perfoptbench`, `evalperf`, `livecodebench`, `terminalbench`, `slopcodebench`, `nofuneval`, `robunfr`, `archcode`, `ralbench`, `failureprocess`, `tictoc`, `llm-perceive-time`.

### Corrections to the brief's characterizations
1. **SWE-bench is not "2403 era."** It is arXiv:**2310.06770** (Jimenez et al., ICLR 2024). Your `refs.bib` entry cites ICLR 2024 with no arXiv ID, so the bib itself is fine — but do not write "2403" anywhere in prose.
2. **EvalPerf (2408.06450)** — your bib title is "Evaluating Language Models for Efficient Code Generation"; that is correct, but note EvalPerf is the *evaluation harness/metric* (DPS, differential performance score) inside that paper, not the paper's title. Say "the EvalPerf harness of Liu et al." not "EvalPerf \cite{}" as if it were the paper name.
3. **SWE-Perf** should now be paired with **SWE-fficiency** (2511.06090, ICML 2026), which is its larger, workload-based successor from Google/Harvard. Citing SWE-Perf alone in 2026 reads as stale.
4. A reviewer will expect **PerfBench** (2509.24091) alongside GSO/SWE-Perf; it is the "real-world performance *bugs*" analogue and is currently missing.

---

## 1. BibTeX block (verified)

```bibtex
% ---------- (a) efficiency-aware code generation and benchmarks ----------

@inproceedings{effibench,
  title     = {{EffiBench}: Benchmarking the Efficiency of Automatically Generated Code},
  author    = {Huang, Dong and Qing, Yuhao and Shang, Weiyi and Cui, Heming and Zhang, Jie M.},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS), Datasets and Benchmarks Track},
  year      = {2024},
  note      = {arXiv:2402.02037}
}

@inproceedings{mercury,
  title     = {Mercury: A Code Efficiency Benchmark for Code Large Language Models},
  author    = {Du, Mingzhe and Luu, Anh Tuan and Ji, Bin and Liu, Qian and Ng, See-Kiong},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS), Datasets and Benchmarks Track},
  year      = {2024},
  note      = {arXiv:2402.07844}
}

@inproceedings{enamel,
  title     = {How Efficient is {LLM}-Generated Code? A Rigorous \& High-Standard Benchmark},
  author    = {Qiu, Ruizhong and Zeng, Weiliang Will and Ezick, James and Lott, Christopher and Tong, Hanghang},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2025},
  note      = {arXiv:2406.06647; the {ENAMEL} benchmark and the eff@k metric}
}

@inproceedings{ecco,
  title     = {{ECCO}: Can We Improve Model-Generated Code Efficiency Without Sacrificing Functional Correctness?},
  author    = {Waghjale, Siddhant and Veerendranath, Vishruth and Wang, Zhiruo and Fried, Daniel},
  booktitle = {Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (EMNLP)},
  pages     = {15362--15376},
  address   = {Miami, Florida, USA},
  publisher = {Association for Computational Linguistics},
  year      = {2024},
  doi       = {10.18653/v1/2024.emnlp-main.859}
}

@inproceedings{pie,
  title     = {Learning Performance-Improving Code Edits},
  author    = {Shypula, Alexander and Madaan, Aman and Zeng, Yimeng and Alon, Uri and Gardner, Jacob and Hashemi, Milad and Neubig, Graham and Ranganathan, Parthasarathy and Bastani, Osbert and Yazdanbakhsh, Amir},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024},
  note      = {Spotlight; arXiv:2302.07867}
}

@inproceedings{swefficiency,
  title     = {{SWE-fficiency}: Can Language Models Optimize Real-World Repositories on Real Workloads?},
  author    = {Ma, Jeffrey Jian and Hashemi, Milad and Yazdanbakhsh, Amir and Swersky, Kevin and Press, Ofir and Li, Enhui and Reddi, Vijay Janapa and Ranganathan, Parthasarathy},
  booktitle = {International Conference on Machine Learning (ICML)},
  year      = {2026},
  note      = {arXiv:2511.06090}
}

@article{perfbench,
  title   = {{PerfBench}: Can Agents Resolve Real-World Performance Bugs?},
  author  = {Garg, Spandan and Zilouchian Moghaddam, Roshanak and Sundaresan, Neel},
  journal = {arXiv:2509.24091},
  year    = {2025}
}

% ---------- (a') measurement validity of efficiency benchmarks ----------

@article{rethinkperfbench,
  title   = {Rethinking Code Performance Benchmarks for {LLMs}},
  author  = {Le, Nhat Minh and Xu, Yisen and Wang, Zhijie and Chen, Tse-Hsun},
  journal = {arXiv:2607.07619},
  year    = {2026}
}

@article{perfbenchaudit,
  title   = {Are Performance-Optimization Benchmarks Reliably Measuring Coding Agents?},
  author  = {Chen, Zhi and Sun, Zhensu and Shi, Yuling and Lo, David and Jiang, Lingxiao},
  journal = {arXiv:2607.01211},
  year    = {2026}
}

@article{dreamfaster,
  title   = {Do {AI} Models Dream of Faster Code? An Empirical Study on {LLM}-Proposed Performance Improvements in Real-World Software},
  author  = {Yi, Lirong and Gay, Gregory and Leitner, Philipp},
  journal = {arXiv:2510.15494},
  year    = {2026},
  note    = {v2, April 2026}
}

@inproceedings{memdivergence,
  title     = {Correctness isn't Efficiency: Runtime Memory Divergence in {LLM}-Generated Code},
  author    = {Rajput, Prateek and Song, Yewei and Bonkoungou, Abdoul Aziz and Olatunji, Iyiola E. and Kabore, Abdoul Kader and Klein, Jacques and Bissyand{\'e}, Tegawend{\'e} F.},
  booktitle = {IEEE/ACM International Conference on Software Engineering, Software Engineering in Practice (ICSE-SEIP)},
  year      = {2026},
  note      = {arXiv:2601.01215}
}

% ---------- (b) performance bugs and performance regression in SE ----------

@inproceedings{jinperfbugs,
  title     = {Understanding and Detecting Real-World Performance Bugs},
  author    = {Jin, Guoliang and Song, Linhai and Shi, Xiaoming and Scherpelz, Joel and Lu, Shan},
  booktitle = {Proceedings of the 33rd ACM SIGPLAN Conference on Programming Language Design and Implementation (PLDI)},
  pages     = {77--88},
  year      = {2012},
  doi       = {10.1145/2254064.2254075}
}

@inproceedings{jsperf,
  title     = {Performance Issues and Optimizations in {JavaScript}: An Empirical Study},
  author    = {Selakovic, Marija and Pradel, Michael},
  booktitle = {Proceedings of the 38th International Conference on Software Engineering (ICSE)},
  pages     = {61--72},
  year      = {2016},
  doi       = {10.1145/2884781.2884829}
}

@inproceedings{perfregchanges,
  title     = {An Exploratory Study of Performance Regression Introducing Code Changes},
  author    = {Chen, Jinfu and Shang, Weiyi},
  booktitle = {IEEE International Conference on Software Maintenance and Evolution (ICSME)},
  pages     = {341--352},
  year      = {2017}
}

@inproceedings{perfscope,
  title     = {Performance Regression Testing Target Prioritization via Performance Risk Analysis},
  author    = {Huang, Peng and Ma, Xiao and Shen, Dongcai and Zhou, Yuanyuan},
  booktitle = {Proceedings of the 36th International Conference on Software Engineering (ICSE)},
  pages     = {60--71},
  year      = {2014},
  doi       = {10.1145/2568225.2568232}
}

@inproceedings{microbench,
  title     = {An Evaluation of Open-Source Software Microbenchmark Suites for Continuous Performance Assessment},
  author    = {Laaber, Christoph and Leitner, Philipp},
  booktitle = {Proceedings of the 15th International Conference on Mining Software Repositories (MSR)},
  pages     = {119--130},
  year      = {2018},
  doi       = {10.1145/3196398.3196407}
}

% ---------- (c) 2026 work on agents degrading code / non-functional properties ----------

@article{agentmaint,
  title   = {Is Agent Code Less Maintainable Than Human Code?},
  author  = {Patel, Shaswat and Hou, Betty Li and Purohit, Arun and Xu, Kai and Pan, Jane and He, He and Chen, Valerie},
  journal = {arXiv:2606.21804},
  year    = {2026}
}

@article{refactorrunaway,
  title   = {``Refactoring Runaway'': Understanding and Mitigating Tangled Refactorings in Coding Agents for Issue Resolution},
  author  = {Tian, Zhao and Zhang, Zifan and Xiao, Tao and Wang, Dong and Kondo, Masanari and Chen, Junjie and Kamei, Yasutaka},
  journal = {arXiv:2605.22526},
  year    = {2026}
}

@article{aidebt,
  title   = {Debt Behind the {AI} Boom: A Large-Scale Empirical Study of {AI}-Generated Code in the Wild},
  author  = {Liu, Yue and Widyasari, Ratnadira and Zhao, Yanjie and Irsan, Ivana Clairine and Chen, Junkai and Lo, David},
  journal = {arXiv:2603.28592},
  year    = {2026}
}

% ---------- optional / defensive citations ----------

@article{ecoprompt,
  title   = {{ECO}: Enhanced Code Optimization via Performance-Aware Prompting for Code-{LLMs}},
  author  = {Kim, Su-Hyeon and Hahn, Joonghyuk and Cha, Sooyoung and Han, Yo-Sub},
  journal = {arXiv:2510.10517},
  year    = {2025}
}

@article{bigobench,
  title   = {{BigO(Bench)} -- Can {LLMs} Generate Code with Controlled Time and Space Complexity?},
  author  = {Chambon, Pierre and Roziere, Baptiste and Sagot, Benoit and Synnaeve, Gabriel},
  journal = {arXiv:2503.15242},
  year    = {2025}
}

@article{jetobench,
  title   = {{JETO-Bench}: A Reproducible Benchmark for Execution Time Improvement Patches in {Java}},
  author  = {Etemadi, Khashayar and Su, Zhendong},
  journal = {arXiv:2606.31767},
  year    = {2026}
}

@article{cleanliness,
  title   = {Does Code Cleanliness Affect Coding Agents? A Controlled Minimal-Pair Study},
  author  = {Trivedi, Priyansh and Schmitt, Olivier},
  journal = {arXiv:2605.20049},
  year    = {2026}
}
```

---

## 2. Comparison table

Threat legend: **HIGH** = a reviewer could plausibly say "this already exists"; **MED** = overlaps a contribution but not the core claim; **LOW** = context/positioning citation only.

| key | what it does | how we differ | threat |
|---|---|---|---|
| `effibench` | 1,000 LeetCode-style problems with expert canonical solutions; 42 LLMs; GPT-4 code averages 3.12× canonical execution time. | Self-contained puzzle functions with efficiency as the stated evaluation axis; we give a *repository* and a purely functional feature request, and never disclose that cost is measured. | LOW |
| `mercury` | 1,889 Python tasks; introduces `Beyond`, a runtime-percentile-weighted pass score (leading models ~65% Pass vs <50% Beyond). | Same disclosure and scope gap; also, `Beyond` is percentile-relative to a human submission pool, whereas our oracle is an absolute, deterministic count of a *named* cost signal with the upstream maintainers' merged fix as ground truth. | LOW |
| `enamel` | Rigorous efficiency benchmark with expert-designed optimal references, level-based inputs, and `eff@k` (Rao–Blackwellized, censoring-aware); no LLM exceeds eff@1 0.5. | ENAMEL isolates *algorithm design ability* under an explicit efficiency objective; we isolate *cost awareness* under no objective at all, and our failure unit is a regression against a working pre-existing mechanism, not a failure to invent one. | LOW |
| `ecco` | Correctness-preserving optimization from a slow program via ICL, execution/NL feedback, and history-conditioned fine-tuning; most methods raise efficiency but degrade correctness. | ECCO hands the model a slow program and says "make it faster"; we hand the agent a fast program and ask for an unrelated feature — the efficient mechanism is *already there* and the failure is destroying it. | MED |
| `pie` | 77k+ human slow→fast C++ edit pairs, gem5-based deterministic measurement; adapted LLMs beat contest-time edits. | Explicit optimization objective on competitive-programming submissions; our tasks are real major-version refactors in 5 languages with no optimization objective. PIE's gem5 argument does support our choice of a deterministic counter. | LOW |
| `swefficiency` | 498 repo-level tasks (numpy/pandas/scipy…): given a codebase *and a slow workload*, match expert speedup while passing repo tests; agents reach <0.15× expert speedup. | The strongest "adjacent" benchmark — but the workload is handed over and the goal is optimization. We invert the setup: the goal is a feature, the cost is hidden, and the score is *did you make it worse*. | MED |
| `perfbench` | 81 real .NET performance-bug-fix tasks; agents may author their own benchmarks; OpenHands ~3%, perf-tooled variant ~20%. | Issue is explicitly a performance bug and the agent is allowed to build its own measurement; in our setting no one tells the agent a cost exists and the oracle is black-box and hidden from the agent. | MED |
| `rethinkperfbench` | Re-runs 1,538 tasks from EffiBench/ENAMEL/EvalPerf/Mercury 30× with statistical testing: only 6.11% of "performant" references are significantly faster; proposes multi-agent perf-test generation. | Directly validates our methodological choice: we do not time anything. Our oracle counts semantic events (iteratee invocations, HTTP requests, materializations, regex compiles, topology evaluations, renders, write amplification), so there is no runtime-noise floor to defend. | LOW (asset) |
| `perfbenchaudit` | Cross-machine replay audit of GSO / SWE-Perf / SWE-fficiency: reference patches satisfy original validity rules in only 39/102, 11/140, 411/498 tasks; rankings flip with the scoring rule. | Same asset: it is the strongest published argument against wall-clock oracles at repo scale, and our counting oracle is machine-invariant by construction. Cite it when defending the black-box counter. | LOW (asset) |
| `dreamfaster` | 65 tasks from performance-critical Java projects with developer-written JMH benchmarks; LLM fixes are volatile and lag humans; puzzle benchmarks are over-optimistic. | Real-world and human-baselined like us, but tasks are explicitly optimization requests and the metric is speedup magnitude; we measure whether an unrequested regression appears at all. | MED |
| `memdivergence` | Shows functionally equivalent, test-passing LLM programs diverge sharply in runtime memory; DMPD/MIS instability metrics; higher temperature raises instability even as pass@1 improves. | Nearest statement of our slogan ("correct ≠ efficient"), but on competitive-programming samples, about *stochastic variance across samples*, with no agent, no repository, no hidden mechanism, and no remediation. | **HIGH (slogan-level)** |
| `jinperfbugs` | 110 real performance bugs from Apache/Chrome/GCC/Mozilla/MySQL; extracts efficiency rules from 25 patches and finds 332 new problems. | The canonical SE grounding for "inefficient use of a reused abstraction is the dominant real-world root cause" — exactly the mechanism our 13 tasks encode. We turn that taxonomy into an executable agent benchmark instead of a static-rule detector. | LOW (asset) |
| `jsperf` | 98 fixed performance issues across 16 JS projects; eight root causes, "inefficient usage" of APIs dominant; fixes are usually a few lines. | Same asset in the JS/TS half of our task set: it justifies why a small, functionally-innocuous edit can be a real regression, and why upstream fixes are short. | LOW (asset) |
| `perfregchanges` | Studies the *code changes* that introduce performance regressions in evolving systems (Hadoop et al.); many regressions come from changes intended to fix something else. | This is our finding, stated for humans a decade earlier and without an agent, an oracle, or a controlled prompt. We should cite it *first* in the SE paragraph — pretending it does not exist is the fastest way to lose an SE reviewer. | **HIGH (framing)** |
| `perfscope` | Performance Risk Analysis: statically scores whether a code change risks a regression, to prioritize regression-test targets. | Predicts regression risk of human commits before testing; we deterministically *detect* regressions in agent commits after the fact, and then intervene on the agent rather than on the test schedule. | MED |
| `microbench` | Evaluates OSS microbenchmark suites for continuous performance assessment; establishes that only large slowdowns (~≥50%) are reliably detectable in typical Java projects. | The empirical basis for our detection threshold discussion: our cost signals regress by orders of magnitude (e.g. 1000×, 40000×), far above the noise regime this paper defines, and we detect them by counting rather than timing. | LOW (asset) |
| `agentmaint` | CodeThread: four frontier agents on four repo-level datasets; agents resolve up to 13.1% fewer tasks when building on agent-written code; classical metrics do not explain the gap. | Measures downstream *task resolution* on agent-authored code; we measure a non-functional, executable cost inside a single task, against a human upstream ground truth. Complementary, not competing. | LOW |
| `refactorrunaway` | 3,691 agent patches: agents tangle unrequested refactorings into fixes 21.4% of the time; tangling hurts compilability but barely correlates with functional accuracy. | The closest work on *unrequested* agent edits, but it scores compilability/accuracy of the tangle; we score the runtime cost consequence of an in-scope edit. Useful support for our claim that agents freely rewrite mechanisms they were not asked to touch. | MED |
| `aidebt` | 302.6k verified AI-authored commits from 6,299 repos; 484k issues introduced, 89.3% code smells; 22.7% still alive at HEAD. | Static-analysis smells at population scale with no execution; we execute and count. Good "the problem is real and accumulating" opener, weak as a measurement precedent. | LOW |
| `ecoprompt` | Performance-aware prompting: distills runtime-optimization instructions from slow/fast pairs plus a symbolic bottleneck advisor; up to 7.81× speedup with no fine-tuning. | **Defensive citation for our C4 intervention.** ECO is a heavyweight, retrieval-and-profiler-backed prompt on explicit optimization tasks; our result is that a *60-word, task-agnostic, procedural* envelope moves 27%→73% on tasks where cost was never mentioned — a perception fix, not an optimization scaffold. | MED |
| `bigobench` | 3,105 problems / 1.19M solutions annotated with inferred time-space complexity; models are far worse at complexity control than at correctness. | Asks models to *hit a stated complexity target*; we ask nothing and check whether they destroyed one. Also a nice citation for "models do not track asymptotics they were not scored on." | LOW |
| `jetobench` | JETO-Mine + 660 mined Java execution-time-improvement patches (91 executable); OpenHands fixes 14.3%; notes OSS Java largely lacks perf tests. | Mining-pipeline sibling of our construction (real merged perf patches as ground truth), but tasks are again presented as performance work. Cite to show our mining methodology is the community norm. | LOW |
| `cleanliness` | Minimal-pair repos, 33 tasks, 660 Claude Code trials: cleanliness does not move pass rate but cuts tokens 7–8% and file revisits 34%. | Measures agent operational footprint as a function of *input* code quality; we measure the cost of the agent's *output*. Cite only if you keep the "code quality matters to agents" framing sentence. | LOW |

**Not found, and worth stating in the paper:** three independent searches failed to surface any benchmark in which (i) the prompt is a purely functional request, (ii) an executable cost signal is measured black-box, and (iii) ground truth is the upstream maintainers' merged fix. The unprompted-regression cell is genuinely empty.

---

## 3. Ready-to-paste LaTeX paragraph (152 words)

```latex
\paragraph{Efficiency-aware evaluation of code models.}
One line of work asks whether models write fast code \emph{when told to}: function-level suites
score generated solutions against expert baselines and efficiency-aware
metrics~\citep{effibench,mercury,enamel}, while PIE and ECCO study correctness-preserving
optimization starting from a deliberately slow program~\citep{pie,ecco}. Repository-scale
successors hand the agent a profiled workload or an explicitly performance-labelled
issue~\citep{gso,sweperf,swefficiency,perfbench,perfoptbench}. In every case the objective is
disclosed, so what is measured is optimization skill. RotCodeBench withholds the objective: the
request is purely functional, and we ask whether an agent notices a cost nobody mentioned. Recent
audits show why this setting demands a different instrument---reference speedups often fail to
replicate across machines~\citep{perfbenchaudit} and benchmark tests frequently fail to expose the
gap they claim to measure~\citep{rethinkperfbench}---so our oracle counts a semantic operation
rather than wall-clock time~\citep{microbench}. Empirically we recover, for agents, a long-standing
software-engineering observation: ordinary feature and fix commits silently introduce
regressions~\citep{jinperfbugs,perfregchanges}.
```

(If you need the SE strand thicker for an SE venue, extend with one sentence: *"Classic studies attribute most real-world performance bugs to inefficient use of an existing abstraction rather than to novel code~\citep{jinperfbugs,jsperf}, and risk-analysis work prioritizes exactly those commits for regression testing~\citep{perfscope}; RotCodeBench encodes that root cause as the task, and the agent as the committer."*)
