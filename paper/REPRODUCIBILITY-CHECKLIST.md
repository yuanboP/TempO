# AAAI-27 Reproducibility Checklist — draft answers

Filled against the AAAI-26 checklist wording (stable across years; AAAI-27 uploads it as a
separate submission field). Each answer is followed by the evidence or the sentence in the
paper that supports it. `⚠` marks answers that are not a clean "yes" and the mitigation.

## General

| Item | Answer | Evidence |
|---|---|---|
| Includes a conceptual outline and/or pseudocode of methods introduced | **yes** | §Task Anatomy states the task triple $(y_0,x,\Omega)$ and the formal admission predicate (two-sided calibration ∧ discriminativeness ∧ audit). |
| Clearly delineates statements that are opinions/hypothesis/speculation from objective facts | **yes** | Findings are stated with their n and source table; the generalization beyond performance is explicitly labelled "plausibly governs" and placed in Discussion. |
| Provides well-marked pedagogical references for less-familiar readers | **yes** | Related Work cites the benchmark families a reader needs (SWE-bench, SWE-Perf/GSO, NFR benchmarks, SlopCodeBench). |

## Datasets

| Item | Answer | Evidence |
|---|---|---|
| A motivation is given for why the experiments are conducted on the selected datasets | **yes** | §Design Principles P1–P4 and the admission funnel; the discriminativeness filter and its interpretive consequence are stated in §Evaluating the Evaluation. |
| All novel datasets introduced are included in a data appendix | **yes** | All 39 scored tasks (13 headline + 15 second wave + 11 post-cutoff control) ship as containerized environments with oracles and both reference patches in the code/data supplement. |
| All novel datasets will be made publicly available with a research-use license | **yes** | Released at submission time, not upon acceptance. Every task derives from a permissively licensed upstream repository (BSD/MIT/Apache-2.0); each ships repository, parent commit, and the merged upstream fix. |
| Datasets from existing literature are cited | **NA** | No task is drawn from an existing benchmark; all are mined from upstream repository history. |
| Datasets from existing literature are publicly available | **NA** | — |
| Non-public datasets are described in detail with justification | **NA** | — |

## Computational experiments

| Item | Answer | Evidence |
|---|---|---|
| Specifies computing infrastructure (hardware/software, versions) | **⚠ partial** | Containerized task environments, harness, and per-provider agentic CLI versions are released with the trials. All eight models are **named**, with effort tiers and evaluation dates; three GPT-5.6 variants were private previews at evaluation time, so those exact endpoints may not be reachable later. Every artifact needed to *re-grade* our runs or to *run any new model* is released. |
| States number and range of values tried per hyper-parameter, with the selection criterion | **yes** | Reasoning-effort is the only swept parameter; all available tiers per provider are reported rather than selected (Table 1). No tuning was performed on the benchmark. |
| Lists all final hyper-parameters used | **yes** | §Configuration: one attempt per task, no retries, provider-default sampling, 30-min agent budget, 10-min verifier budget, web search disabled at the scaffold level, effort per tier. |
| Describes seed handling if the method depends on randomness | **⚠ partial** | Commercial endpoints do not expose seeds. Mitigation: variability is *measured* rather than assumed — five pairs of runs repeat a configuration with nothing changed, giving an observed run-to-run swing of 0–3 tasks out of 13. The paper states this noise floor explicitly and refuses to interpret any difference inside it. |
| States the number of algorithm runs used to compute each reported result | **yes** | Per-cell N in Table 1 ($N$ column, 304 scored trials total); per-wave counts for every intervention arm (Table 3). |
| Analysis goes beyond single-dimensional summaries to include variation/confidence | **yes** | Bootstrap 95% intervals on per-tier cells (half-widths 0.12–0.23 WSS); an empirically measured run-to-run noise floor from five repeat pairs; the (pass rate, rot rate) pair reported alongside WSS; weight-sensitivity analysed on a tier-matched pair. |
| Significance judged using appropriate statistical tests | **yes** | Wilcoxon signed-rank, paired by task within one model–tier, for the intervention: $W=28$, $p=0.008$ (cost envelope), $p=0.031$ (generic advice). Per-tier differences are explicitly **not** claimed as significant. |
| Formally describes evaluation metrics and motivates them | **yes** | §Metrics gives $\mathrm{rot}$ and $\mathrm{WSS}_w$ in closed form and argues the choice, including a tier-matched demonstration that a three-task lead at $w{=}1$ becomes an exact tie at $w{=}0$. |
| All source code for conducting and analyzing experiments is included | **yes** | Task builders, oracles, dispatch scripts, re-adjudication scripts, scoring, statistical tests (`stats_paired_tests.py`), and three guards are released: `verify_paper_numbers.py` (table vs canonical data), `check_paper_vs_data.py` (recomputes nine headline numbers from source and confirms the compiled PDF states each), and `page_budget.py`. |
| Source code will be publicly available with a research-use license | **yes** | Released at submission, research-use license. |
| Pre-processing code included | **yes** | Mining, task-build, and regrade-packaging scripts are included. |
| New-method source code carries implementation comments referencing the paper | **yes** | Oracles document the cost signal they count and the calibration margin they enforce. |

## Responsible research practices

| Concern | How addressed |
|---|---|
| Contamination / memorization | Three instruments, all reported in-body: closed-book recall probes (6/13 headline tasks recallable, retained but excluded from construction claims), a verbatim-overlap audit whose false positives we document, and an 11-task post-cutoff control set mined only from commits merged after every evaluated model's knowledge cutoff. Rot replicates on the control set (38%/44%). |
| Retrieval of the upstream fix during a trial | Web search is disabled at the scaffold level for every scored trial. |
| LLM-assisted annotation | The trajectory coding is a two-layer protocol: a deterministic layer decides the retrieval class, an LLM layer assigns the rest with mandatory item-level citations. A **blind second coding of every trajectory** reports agreement on the frame the paper uses (83%, $\kappa=0.73$ four-way; 89%, $\kappa=0.68$ on the load-bearing split), both codings put the headline share at exactly 78%, and the paper drops the sub-split the reliability check does not support. |
| Instrument validity | Six oracle-disease classes (E1–E6) were found by auditing our own instruments against field trials; repair re-adjudicated 456 historical verdicts. Verdicts from different oracle versions are never mixed, and the intervention arms were re-adjudicated under repaired oracles so that grader repair cannot masquerade as a treatment effect. |
| Human subjects / sensitive data | None. All source material is public open-source repository history. |
| Generative-AI use in manuscript preparation | To be disclosed in the camera-ready per AAAI policy; authors are responsible for all content. |

## Known non-"yes" answers, consolidated

1. **Private-preview endpoints** (infrastructure item). All models are named, but three GPT-5.6 variants were private previews, so a third party may not be able to reach those exact endpoints. Everything else is released; anyone can re-grade our artifacts and run any new model.
2. **No seed control** (randomness item). Not exposed by commercial endpoints; mitigated by five repeat pairs that measure the noise floor (0–3 of 13 tasks) and by refusing to interpret any difference inside it.
