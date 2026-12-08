# AAAI-27 Reproducibility Checklist — draft answers

Working answers for the separate AAAI-27 reproducibility field. Each answer
points to evidence in the current main paper, supplement, or review artifact.
`⚠` marks answers that are not a clean "yes" and the mitigation.

## General

| Item | Answer | Evidence |
|---|---|---|
| Includes a conceptual outline and/or pseudocode of methods introduced | **yes** | Figure 2 and §Task Anatomy show the complete construct: pre-change repository plus performance-silent request, functional gate, cost oracle, three verdicts, and reference-only construct checks. |
| Clearly delineates statements that are opinions/hypothesis/speculation from objective facts | **yes** | Rates are explicitly scoped to the outcome-conditioned challenge set; §Where Does Rot Appear? distinguishes observed association from the intervention in §Making the Constraint Explicit. |
| Provides well-marked pedagogical references for less-familiar readers | **yes** | Related Work separately covers repository benchmarks, efficiency benchmarks, implicit requirements, and process studies, including SWE-bench, SWE-Perf, FormulaCode, and SlopCodeBench. |

## Datasets

| Item | Answer | Evidence |
|---|---|---|
| A motivation is given for why the experiments are conducted on the selected datasets | **yes** | §Design Principles defines the mined, performance-silent, auditable, and declared-cost criteria; §Mining and Quality Control explains the admission process and challenge-set scope. |
| All novel datasets introduced are included in a data appendix | **yes** | The artifact contains all 17 scored tasks and the separate 11-task post-cutoff temporal audit, with pinned environments, functional/cost oracles, careful references, and construct-calibration records. The supplement provides the complete task and cost-signal roster. |
| All novel datasets will be made publicly available with a research-use license | **yes** | The anonymous code/data artifact is released with the submission under a research-review license; third-party repository source remains under its original permissive license. |
| Datasets from existing literature are cited | **NA** | No task is drawn from an existing benchmark; all are mined from upstream repository history. |
| Datasets from existing literature are publicly available | **NA** | — |
| Non-public datasets are described in detail with justification | **NA** | — |

## Computational experiments

| Item | Answer | Evidence |
|---|---|---|
| Specifies computing infrastructure (hardware/software, versions) | **⚠ partial** | All eight public models, 26 model–effort settings, provider CLI families, and pinned task environments are identified. Hosted-provider hardware is not exposed; the released environments and oracles support independent evaluation with a new model. |
| States number and range of values tried per hyper-parameter, with the selection criterion | **yes** | Reasoning effort is the only swept parameter, with up to five provider-supported tiers. All 26 settings are reported rather than selected. The paired analysis anchors models with a verified medium tier on medium; Kimi low/high/max is reported in the complete table and excluded from that comparison. |
| Lists all final hyper-parameters used | **yes** | §Experimental Setup states one attempt per configuration–task cell, no within-run retries, provider-default sampling, the reported effort tier, disabled server-side search, and no task-container egress. |
| Describes seed handling if the method depends on randomness | **⚠ partial** | Hosted endpoints do not expose seeds. The paper therefore reports a one-shot 26×17 grid, labels all comparisons as within-system and within-scaffold, and does not interpret vendor effort labels as comparable across providers. |
| States the number of algorithm runs used to compute each reported result | **yes** | Table 1 reports $N=17$ for each of 26 configurations, totaling 442 one-shot configuration–task cells. The primary intervention contains 102 paired model–task comparisons; the temporal audit contains 22 control cells, including 11 Luna-max cells. |
| Analysis goes beyond single-dimensional summaries to include variation/confidence | **yes** | Pass, rot, and WSS are reported together; effort and intervention effects use within-task paired directions; the supplement reports WSS-weight sensitivity and measured repeat variation. |
| Significance judged using appropriate statistical tests | **⚠ partial** | The medium-anchored effort analysis uses a two-sided sign test over 16 matched comparisons ($p=0.0042$; ties retained in the denominator); the primary intervention uses a two-sided sign test over 41 non-ties ($p=0.0004$); the awareness association uses Fisher's exact test ($p=0.0001$, $n=186$). The same 17 tasks recur across configurations, so these tests describe the paired cell evidence and should not be interpreted as task-independent population inference. |
| Formally describes evaluation metrics and motivates them | **yes** | §Metrics defines functional pass, rot among functionally correct solutions, and $\mathrm{WSS}_{1/2}$ in closed form; captions state the pooling unit. The supplement reports sensitivity over $w\in\{0,\tfrac12,1\}$. |
| All source code for conducting and analyzing experiments is included | **⚠ partial** | Every task ships as a runnable Harbor environment with its oracle and careful reference. The artifact includes the canonical 442-cell index and a standard-library-only `scripts/recompute.py --check` command that rejects missing, duplicate, or inconsistent cells and regenerates the released aggregates. Provider credentials, private dispatch infrastructure, and raw workspaces are not distributed. |
| Source code will be publicly available with a research-use license | **yes** | The anonymous code/data artifact is released with the submission under its included research-review license. |
| Pre-processing code included | **⚠ partial** | The canonical cell-selection record and deterministic validation/aggregation code are included, so the reported tables require no manual preprocessing. Candidate-mining and private dispatch utilities are outside the anonymous review artifact. |
| New-method source code carries implementation comments referencing the paper | **yes** | Oracles document the cost signal they count and the calibration margin they enforce. |

## Responsible research practices

| Concern | How addressed |
|---|---|
| Contamination / memorization | A closed-book probe covers nine scored tasks and finds 2/9 potentially recallable; rot is lower on those tasks (8%) than on the five clean tasks (38%). A separate overlap audit and an 11-task post-cutoff temporal audit reproduce the analysis from different angles; Luna max has five efficient, three cost-gap, and three incorrect outcomes, or 38% rot among eight functionally correct solutions. |
| Retrieval of the upstream fix during a trial | Task containers have no outbound network and all 130 attempted upstream fetches failed. Trials exposed to a separate pre-crawled search channel are ineligible; every reported replacement was run with server-side search disabled. |
| LLM-assisted annotation | Failure-stage codes require item-level trajectory citations. A blind second coder re-coded 129 trajectories: 90% four-way agreement ($\kappa=0.65$) and 100% agreement on the load-bearing retrieval-versus-post-retrieval split. The broader awareness analysis relies on the within-task association rather than absolute prevalence. |
| Instrument validity | Every final oracle is checked against six recurrent failure modes and calibrated with careful and naive references through the same hook. All reported cells use one final validated oracle specification; a separate pre-change construct check excludes seven candidates that reflect legacy cleanup rather than patch-induced rot. |
| Human subjects / sensitive data | None. All source material is public open-source repository history. |
| Generative-AI use in manuscript preparation | To be disclosed in the camera-ready per AAAI policy; authors are responsible for all content. |

## Environment drift, and what was repaired

A pinned commit does not pin a build. Three task images stopped building between
the grid runs and 2026-11-07, each because an unpinned build input moved under
them. None is a defect in the task, and each repair was verified not to move the
instrument.

| Task | What drifted | Repair | Verification |
|---|---|---|---|
| `perfprep-cement-file-log` | `pdm-backend` 2.5.0 (2026-09-30) began rejecting the repository's `dynamic = ["version", "README"]`, so an unpinned backend refused to build cement | pin `pdm-backend==2.4.9`, build isolation off, `setuptools`/`wheel` in the project venv | the careful reference still grades `PASS(efficient)`, records 0/0/1 against a budget of 10 (`scripts/careful_check.py`) |
| `perfprep-composer-search` | `php:8.0-cli` is a bullseye image; `deb.debian.org` serves a bullseye-security index whose advertised package files are gone, and `apt-get install` 404s | source list repointed at the frozen `archive.debian.org` | image builds; the frozen archive keeps building the same way |
| all tasks, agent setup | `@moonshot-ai/kimi-code` began importing `zlib.createZstdDecompress`, which needs Node 22.15+, and several images pin their own Node 18/20 for the oracle | install Node 22 under `/opt`, invoke the CLI through a wrapper that names its interpreter, leave the image's `node` on `PATH` | the agent reaches its model on both image shapes; the image's Node is unchanged after setup |

Two further failures are properties of the host rather than of the tasks. Five
images build an x86 toolchain or run an x86 binary and die under arm64
emulation; they were run on x86 instead. One task wrote its reward outside
`/logs/verifier`, which a read-only task mount turned into a missing-reward
error even though the oracle had printed its verdict.

## Known non-"yes" answers, consolidated

1. **Hosted inference infrastructure.** Provider-side hardware is not exposed. Models, effort settings, scaffold families, pinned task environments, and all grading artifacts are disclosed.
2. **No seed control.** Commercial endpoints do not expose seeds. Results are reported as one pre-specified attempt per configuration–task cell, and effort comparisons remain within each model and scaffold.
3. **Task dependence in significance tests.** The 17 scored tasks recur across configurations. The reported paired and exact tests quantify the observed cell-level directions; they do not establish a task-independent prevalence estimate.
