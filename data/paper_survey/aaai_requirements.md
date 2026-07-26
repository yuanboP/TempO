# AAAI-27 Submission Requirements for a Benchmark/Dataset Paper (surveyed 2026-07-26)

Target = **AAAI-27** (Montréal, Feb 16-23 2027). CFP is out. Abstracts **2026-07-21**, full papers **2026-07-28**, supplementary + code **2026-07-31**, Phase-1 rejects 2026-09-24, feedback 2026-10-19..25, final 2026-11-30.
Sources: [Submission Instructions](https://aaai.org/conference/aaai/aaai-27/submission-instructions/) · [Main Track Call](https://aaai.org/conference/aaai/aaai-27/main-technical-track-call/) · [Review Process](https://aaai.org/conference/aaai/aaai-27/review-process/) · [AAAI-26 Repro Checklist](https://aaai.org/conference/aaai/aaai-26/reproducibility-checklist/) · [AAAI Publication Policies](https://aaai.org/aaai-publications/aaai-publication-policies-guidelines/)

## 1. Page limits
- "Submissions are limited to **7 pages of main content**, with a maximum total length of **9 pages**. Any pages beyond page 7 are reserved exclusively for references." (Main Track Call). So: 7 technical + up to 2 references-only. US Letter, AAAI two-column style, PDF, Type1/TrueType.
- **Change vs AAAI-26:** in AAAI-26 the checklist was appended after references and did not count to the limit; in **AAAI-27 the checklist is uploaded in a separate submission field** and is shown to reviewers.
- Supplementary/appendix: allowed (technical supplement PDF, multimedia, code+data archive), due **3 days after** the paper deadline. **Reviewers are NOT obliged to consult it** — "the main submission ... should be self-contained." Anything decision-relevant must be in the 7 pages.
- Anonymous (double-blind); no acknowledgements in the review version; dual-submission to archival venues barred (arXiv preprint OK).

## 2. Reproducibility checklist — mandatory
"All authors must complete a reproducibility checklist" and submit it at submission time. Reviewers evaluate reproducibility and **it contributes to the decision**. Critical: materials that "will be released after acceptance or publication" **must not be treated as evidence of reproducibility** — reviewers are told to assume they will not be available. Item wording (AAAI-26 text, stable across years):

(a) New dataset/benchmark — Dataset section:
- "A motivation is given for why the experiments are conducted on the selected datasets" (yes/partial/no/NA)
- "All novel datasets introduced in this paper are included in a data appendix" (yes/partial/no/NA)
- "All novel datasets introduced in this paper will be made publicly available upon publication of the paper **with a license that allows free usage for research purposes**" (yes/partial/no/NA)
- "All datasets drawn from the existing literature are accompanied by appropriate citations" (yes/no/NA)
- "All datasets drawn from the existing literature are publicly available" (yes/partial/no/NA)
- "All datasets that are not publicly available are described in detail, with explanation why publicly available alternatives are not scientifically satisficing" (yes/partial/no/NA)

(b) Closed-source commercial models — Computational Experiments section:
- "This paper specifies the computing infrastructure used for running experiments (hardware and software), including GPU/CPU models; amount of memory; operating system; names and versions of relevant software libraries and frameworks" (yes/partial/no) → for API models this means **model IDs, API versions, dates, decoding params**.
- "This paper states the number and range of values tried per (hyper-)parameter during development of the paper, along with the criterion used for selecting the final parameter setting" (yes/partial/no/NA)
- "This paper lists all final (hyper-)parameters used for each model/algorithm in the paper's experiments" (yes/partial/no/NA) → reasoning-effort, temperature, max turns, scaffold version.
- "If an algorithm depends on randomness, then the method used for setting seeds is described in a way sufficient to allow replication of results" (yes/partial/no/NA)
- "This paper states the number of algorithm runs used to compute each reported result" (yes/no)
- "Analysis of experiments goes beyond single-dimensional summaries of performance (e.g., average; median) to include measures of variation, confidence, or other distributional information" (yes/no)
- "The significance of any improvement or decrease in performance is judged using appropriate statistical tests (e.g., Wilcoxon signed-rank)" (yes/partial/no)
- "This paper formally describes evaluation metrics used and explains the motivation for choosing these metrics" (yes/partial/no)
- "All source code required for conducting and analyzing the experiments is included in a code appendix" / "... will be made publicly available upon publication ... with a license that allows free usage for research purposes" / "Any code required for pre-processing data is included in the appendix" / "All source code implementing new methods have comments detailing the implementation, with references to the paper where each step comes from" (all yes/partial/no)

(c) Human/LLM annotation — no dedicated annotation section exists. It is covered by the General items ("Includes a conceptual outline and/or pseudocode description of AI methods introduced"; "Clearly delineates statements that are opinions, hypothesis, and speculation from objective facts and results"), by the dataset items above, and by the **review criterion on "responsible research practices (e.g., with respect to human subject studies, use of sensitive data, as well as data and algorithmic bias)"**. There is no AAAI IRB/consent form, but reviewers score this dimension.

## 3. Proprietary models & LLM-use disclosure
- **No AAAI policy specifically governs evaluating or naming proprietary models.** Nothing forbids anonymizing vendors, but the checklist items above (infrastructure/versions/hyperparameters) and the "not publicly available ... explain why public alternatives are not scientifically satisficing" item are the levers reviewers will pull.
- LLM use by authors: "Authors may judiciously use generative AI tools, such as large language models and image generators, in preparing their scholarly manuscripts," but authors are **fully responsible for all submitted material**. AAAI policy: an AI system "does not satisfy the criteria for authorship," cannot be a citable source, and its use "is allowed only if its role is properly documented in the manuscript." Plagiarism/fabricated references are investigated and sanctioned.

## 4. Dataset/benchmark track
- **AAAI-27 has NO Datasets & Benchmarks track.** Only two special tracks: **AI for Social Impact** (rubric weights fit between technique and a socially important problem over technical novelty) and **AI Alignment** (scalable oversight, mechanistic interpretability, empirical robustness evaluation, red-teaming, safe-by-design; "papers releasing open datasets, reproducible code, or practical evaluation tools are especially encouraged"). Special tracks use a **different rubric** and there is **no transfer** between tracks — the choice is irreversible at submission.
- Our paper's natural home is the **Main Technical Track** (contribution type "empirical"); AI Alignment is a defensible alternative if framed as evaluation/oversight of agent failure modes. Full AIA-27 rubric was still TBA at survey time — recheck https://aaai.org/conference/aaai/aaai-27/aia-call/.

## 5. Reviewer-facing guidance
- Reviewers assess: "significance and novelty of the contributions (research problems or questions addressed, methods, experiments, analyses)"; "theoretical and/or empirical soundness of the claims, their relevance to the AAAI community, and clarity of exposition"; adherence to responsible research practices; and reproducibility measures. Papers "exploring new territory or point[ing] out new directions" are preferred over incremental advances.
- Process: two phases; Phase 1 = 3 reviewers with early reject and no author feedback; Phase 2 adds reviewers up to 5; single author-feedback window; SPC/AC discussion then decisions. AAAI-26 also attached one non-decisional AI-generated review per paper (no scores).
- **No public numeric score scale.** AAAI does not publish the review form; do not design the paper around an assumed 1-10 rating. The reviewer instructions ask for a neutral 4-10 sentence summary then an overall assessment, so **the abstract/intro must survive being paraphrased by a hostile reader**.

## ACTION CHECKLIST — our paper (13 mined tasks, deterministic runtime oracles, 8 anonymized commercial models, LLM-assisted trajectory coding)
1. **Reformat to 7+2.** Current draft must fit 7 pages of content; move all per-task tables, oracle listings, and prompt text to the technical appendix, but keep the headline table, the rot metric definition, and one qualitative example in-body.
2. **De-anonymize the 8 models, or justify it.** Anonymization is our biggest reproducibility liability: it defeats the infrastructure/hyperparameter checklist items and invites "not reproducible." If NDA-bound (private-preview models), state the constraint explicitly, report exact model IDs + API dates for every model we *can* name, and add a paragraph answering "why publicly available alternatives are not scientifically satisficing."
3. **Release the benchmark at submission, under a research-use license.** Repo + task manifests + oracle scripts + Docker images in the code/data supplement by 2026-07-31. Do not write "will be released upon acceptance" anywhere — it is explicitly discounted.
4. **State n and variance.** For each cell report number of trials (we know single-sample variance is large), report pass@any vs pass@1 separately, add CIs, and run a paired significance test (Wilcoxon signed-rank) for every claimed model/effort difference — three separate checklist items depend on this.
5. **Specify all decoding/scaffold hyperparameters:** scaffold (terminus-2), turn caps, reasoning-effort per model, temperature, timeouts, retries. Footnote the grok reasoning-effort silent-drop as a known uncontrolled parameter.
6. **Document the pipeline formally:** pseudocode for task mining, the oracle contract, and the pass/regress decision rule. Checklist General item #1 requires a conceptual outline/pseudocode.
7. **Motivate the 13 tasks.** Checklist requires a motivation for dataset selection: state the mining criteria, the easy-task filter, and why 13 (small-n) is defensible; cite upstream repos and their licenses for every mined task.
8. **Disclose LLM-assisted trajectory coding as method, not as authorship.** Give the judge model+version, prompt, rubric, and a human-agreement number (Cohen's kappa on a sampled subset). Separately add a one-line manuscript-preparation disclosure of generative-AI use.
9. **Address contamination and responsible-research explicitly:** the post-cutoff control group (11 tasks >2026-02-16), web-search disablement, and the codex web-search contamination audit belong in-body — reviewers score "responsible research practices."
10. **Fill and upload ReproducibilityChecklist.tex separately** (new for AAAI-27); target honest "yes" on every dataset and computational-experiments item, and pre-empt each remaining "partial" with a sentence in the paper.
11. **Pick the track before submitting** (no transfer). Default Main Track; if we reframe toward agent self-awareness/oversight, submit to AI Alignment and rewrite the contribution statement for its rubric.
12. **Anonymize the submission** (no acknowledgements, no repo URL that reveals us — use an anonymized mirror) and confirm no archival dual submission.
