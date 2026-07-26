# Citation audit — `paper/aaai-v3-7page/main.tex` + `refs.bib`

Audited 2026-07-26. Scope: **every key actually `\citep`/`\citet`-ed in
`paper/aaai-v3-7page/main.tex` (42 keys)**. Each was checked against a primary
source (arXiv `/abs`, ACL Anthology, PMLR, NeurIPS/OpenReview proceedings,
Crossref/IEEE) for: existence of the title, first author, arXiv ID / DOI /
venue / year, and whether the abstract supports what our sentence attributes
to it. `refs.bib` was **not** edited.

Note: `paper/aaai-v3-7page/refs.bib` is byte-identical to `paper/refs.bib`.
The v4 draft (`paper/aaai-v4-fullframe/main.tex`) uses a subset of the same
42 keys, so this audit covers it too.

**Headline: A (verified) = 32 · B (wrong/incomplete metadata) = 10 · C (cannot
verify / likely fabricated) = 0.** No fabricated reference was found. Every
arXiv ID resolves, including all the future-looking `26xx.xxxxx` ones.

---

## Table

| key | status | correction needed | source URL |
|---|---|---|---|
| `llm-perceive-time` | **A** | none — arXiv:2604.00010, Aniketh Garikaparthi, ICLR 2026 ICBINB workshop. Abstract: pre-task estimates exceed actual by 4–7×, "lack experiential grounding in their own inference time" → supports our "anchoring on human-scale time". | https://arxiv.org/abs/2604.00010 |
| `swebench` | **A** | none (Jimenez et al., ICLR 2024, arXiv:2310.06770). | https://arxiv.org/abs/2310.06770 |
| `livecodebench` | **B** | Published at **ICLR 2025**, not an arXiv-2024 preprint. Change to `booktitle={ICLR}, year={2025}` (OpenReview `chfJJYC3iL`). | https://iclr.cc/virtual/2025/poster/29033 |
| `terminalbench` | **A** | none — arXiv:2601.11868, Mike A. Merrill first author, 17 Jan 2026, 89 terminal tasks. | https://arxiv.org/abs/2601.11868 |
| `effibench` | **A** | none — NeurIPS 2024 Datasets & Benchmarks confirmed; optional `pages={11506--11544}`. | https://openreview.net/forum?id=30XanJanJP |
| `mercury` | **A** | none — NeurIPS 2024 D&B confirmed (OpenReview `vyraA7xt4c`). | https://proceedings.neurips.cc/paper_files/paper/2024/hash/1df1df43b58845650b8dada00fca9772-Abstract-Datasets_and_Benchmarks_Track.html |
| `evalperf` | **B** | Published at **COLM 2024** (OpenReview `IBCBMeAhmC`); bib lists it as an arXiv-only 2024 article. Also **duplicate of `liu2024evalperf`** (same arXiv:2408.06450) — one must go. | https://openreview.net/forum?id=IBCBMeAhmC |
| `pie` | **A** | none — ICLR 2024 Spotlight confirmed on the PDF header; arXiv:2302.07867. | https://arxiv.org/abs/2302.07867 |
| `ecco` | **A** | none — EMNLP 2024 main, pages 15362–15376, DOI `10.18653/v1/2024.emnlp-main.859` all exact. | https://aclanthology.org/2024.emnlp-main.859/ |
| `gso` | **B** | Published at **NeurIPS 2025 Datasets & Benchmarks Track** (OpenReview `I5qDL315bQ`); bib says arXiv-only. Title/first author/ID correct. | https://proceedings.neurips.cc//paper_files/paper/2025/hash/ddd98389004161943e646322a16348c3-Abstract-Datasets_and_Benchmarks_Track.html |
| `sweperf` | **B** (stale, low urgency) | arXiv comments now read **"Accepted by ICML 2026"**; currently cited as a 2025 preprint. Title/author/ID correct. | https://arxiv.org/abs/2507.12415 |
| `swefficiency` | **A** | none — arXiv:2511.06090, Jeffrey Jian Ma first author, author list matches exactly, arXiv comment confirms **ICML 2026**. | https://arxiv.org/abs/2511.06090 |
| `perfbench` | **A** | none — arXiv:2509.24091, Spandan Garg, 81 .NET perf-bug tasks, ~3%→~20% agent success. | https://arxiv.org/abs/2509.24091 |
| `perfoptbench` | **A** | none — arXiv:2607.07744 (8 Jul 2026), Yingyun Cui first author. | https://arxiv.org/abs/2607.07744 |
| `formulacode` | **A** | none — arXiv:2603.16011, Atharva Sehgal first author, 957 mined bottlenecks; v3 revised 17 Jul 2026. | https://arxiv.org/abs/2603.16011 |
| `perfbenchaudit` | **A** | none — arXiv:2607.01211, Zhi Chen first author. Abstract directly supports our "reference speedups often fail to replicate across machines" (39/102 GSO, 11/140 SWE-Perf, 411/498 SWE-fficiency valid in cross-machine replay). **Duplicate of `chen2026perfbenchvalidity`** (same paper, same ID) — one must go. | https://arxiv.org/abs/2607.01211 |
| `rethinkperfbench` | **A** | none — arXiv:2607.07619, Nhat Minh Le first author. Supports our "benchmark tests frequently fail to expose the gap they claim to measure" (only 6.11% of optimized impls beat baseline under original tests; 209/308 had improvements the tests missed). | https://arxiv.org/abs/2607.07619 |
| `jinperfbugs` | **A** (metadata) / prose caveat | Metadata exact: PLDI 2012 (33rd), pp. 77–88, DOI `10.1145/2254064.2254075`. **Attribution is overstated**: 29/109 bugs "were not born buggy"; the largest *introduction* category is Workload Issues (41/109), API-misunderstanding is 31/109. Soften "most of them arising from inefficient use of an existing abstraction" → "frequently / a leading cause". Also this paper studies *bugs*, not commits. | https://pages.cs.wisc.edu/~shanlu/paper/pldi118-jin.pdf |
| `perfregchanges` | **B** + prose caveat | Title/authors/pages/year/venue correct but **DOI missing**: add `doi={10.1109/ICSME.2017.13}` and venue string "2017 IEEE International Conference on Software Maintenance and Evolution (ICSME)". Supports the *commit* half strongly ("the majority of the performance regressions are introduced while fixing other bugs"); does **not** support "rather than novel code" — their largest root-cause sub-pattern is new functionality. | https://doi.org/10.1109/ICSME.2017.13 |
| `nofuneval` | **B** | Published at **COLM 2024** (PDF header: "Published as a conference paper at COLM 2024"); bib lists arXiv-only. Concept-hint claim **is** supported (CoCo prompting is top strategy in 99/135 cases; hints "do not reveal the actual edits"). Caveat: for latency/resource-utilization the metric is DiffBLEU (edit similarity), not measured speedup. | https://arxiv.org/abs/2401.15963 |
| `robunfr` | **A** | none — arXiv:2503.22851, Feng Lin first author, arXiv-only. Supports "models neglect unstated quality attributes" (Pass@1 drops up to 39% with NFRs). | https://arxiv.org/abs/2503.22851 |
| `archcode` | **A** | none — ACL 2024 Long confirmed. Optional enrichment: `pages={13520--13552}`, `doi={10.18653/v1/2024.acl-long.730}`. | https://aclanthology.org/2024.acl-long.730/ |
| `slopcodebench` | **A** | none — arXiv:2603.24755, Gabriel Orlanski first author, v1 25 Mar 2026 / **v2 7 May 2026** (the `note` about citing v2 is accurate). Abstract supports "static style proxy (complexity concentration and duplication)" and "leaves pass rates intact" ("agents pass checkpoints while producing code that erodes and bloats with each turn"), and our "their prompt-level mitigation echoes our intervention" ("Explicit quality guidance reduces initial verbosity and erosion by up to a third, without affecting degradation rates"). Minor: "hand-authored Python specifications" is not confirmable from the abstract — verify against the paper body. | https://arxiv.org/abs/2603.24755 |
| `ataei2025elicitron` | **A** | none — JCISE 25(2):021012, DOI `10.1115/1.4067388`, all six authors and page correct. Supports latent-needs claim ("identifying a greater number of latent needs than conventional human interviews"). Note the arXiv version's title says "An LLM Agent-Based…"; we cite the journal title, which is right. | https://asmedigitalcollection.asme.org/computingengineering/article/25/2/021012/1210336/ |
| `wu2025humanevalcomm` | **B** (minor) | TOSEM 2025, DOI `10.1145/3715109`, arXiv:2406.00215 all correct. Missing ACM coordinates: `volume=34, number=7, articleno=189, pages=1--42`; the ACM title uses plural "LLM **Agents**". Claim supported (762 modified HumanEval descriptions injecting inconsistency/ambiguity/**incompleteness**; measures clarifying-question behaviour). | https://dl.acm.org/doi/10.1145/3715109 |
| `vijayvargiya2026ambigswe` | **A** | none — arXiv:2502.13069 **current title matches exactly**, all five authors match, comments field says "Accepted at ICLR 2026". (The v1 title differed; our bib uses the current one.) | https://arxiv.org/abs/2502.13069 |
| `jia2025specfix` | **B** | Published at **ASE 2025** (40th IEEE/ACM Intl. Conf. on Automated Software Engineering, IEEE Xplore doc 11334557); bib cites it as a 2025 preprint. Title/authors correct (v1 had a different title). Claim "repairing the prompt before generation" is exactly right. | https://ieeexplore.ieee.org/document/11334557/ |
| `duan2025multicodeif` | **A** (metadata) / prose caveat | arXiv:2507.00699 correct; benchmark **is** named MultiCodeIF. Two wording issues in our sentence: (i) "abstract or **global**" — "global" is not the paper's axis; supported axes are explicit-vs-implicit/abstract and single-level 54.5% → multi-level 18.8%; (ii) "closes the gap with multi-turn feedback" overstates 63.0% → 83.4% — use "narrows". | https://arxiv.org/abs/2507.00699 |
| `dente2026constraintdecay` | **A** | none — arXiv:2605.06445 (7 May 2026), Francesco Dente / Dario Satriani / Paolo Papotti exactly as listed. Abstract supports "agents shed structural constraints as they accumulate" (constraint decay; ~30-point assertion pass-rate loss as structural demands increase). | https://arxiv.org/abs/2605.06445 |
| `bondarenko2025specgaming` | **A** (metadata) / attribution caveat | arXiv:2502.13295, all four authors correct (arXiv renders the title sentence-case). Caveat: the paper is objective-gaming in a chess environment (o3/R1 hack by default); it has no explicit **spec-vs-verifier conflict** construct. That construct is ImpossibleBench's — reorder the citation so `zhong2025impossiblebench` is primary. | https://arxiv.org/abs/2502.13295 |
| `zhong2025impossiblebench` | **A** | none — exact title verified, Ziqian Zhong / Aditi Raghunathan / Nicholas Carlini, arXiv:2510.20270. Abstract is a verbatim match for our sentence: "direct conflicts between the natural-language specification and the unit tests". | https://arxiv.org/abs/2510.20270 |
| `cemri2025mast` | **B** | Title and first author correct, but **published at NeurIPS 2025 Datasets & Benchmarks Track** (OpenReview `fAjbYBmonr`) — bib has no venue. MAST = 14 failure modes / 3 categories confirmed. Note the camera-ready renamed category 1 from "specification issues" to "system design issues" (our prose doesn't quote it, so no text change needed). | https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html |
| `zhu2025agenterror` | **A** | none — arXiv:2509.25370, Kunlun Zhu first author; **AgentErrorTaxonomy confirmed** (plus AgentErrorBench, AgentDebug). Cosmetic only: arXiv title lowercases "can". | https://arxiv.org/abs/2509.25370 |
| `zhang2025whowhen` | **A** | none — every disputed field confirmed against PMLR: **v267 = ICML 2025**, **pages 76583–76599**, **Spotlight**, Who&When dataset (127 MAS failure logs). PMLR key `zhang25cq`. | https://proceedings.mlr.press/v267/zhang25cq.html |
| `failureprocess` | **A** | none — arXiv:2607.09510 (10 Jul 2026), Xiangxin Zhao first author; 1,794 trajectories / 63k steps over Terminal-Bench-style CLI agents, matching our "type causes over Terminal-Bench". | https://arxiv.org/abs/2607.09510 |
| `schmied2025greedy` | **A** | none — arXiv:2504.16078, all five authors in order. Abstract names the concept verbatim: "the *knowing-doing gap*, the inability to effectively act on knowledge present in the model". **Do not add a NeurIPS venue** — no NeurIPS record exists; only an EXAIT@ICML 2025 workshop entry. arXiv-only as written is correct. | https://arxiv.org/abs/2504.16078 |
| `cheng2026knowingdoing` | **A** | none — arXiv:2605.14038 (13 May 2026, v2 17 May), Yize Cheng first author, all five authors match. Abstract supports "representational treatment in tool use" (probe directions near-orthogonal in late layers; failure at the cognition→action transition). | https://arxiv.org/abs/2605.14038 |
| `liu2024lostmiddle` | **A** | none — TACL vol. 12, pp. 157–173, 2024 confirmed exactly; all seven authors correct. Optional: add `doi={10.1162/tacl_a_00638}`. | https://aclanthology.org/2024.tacl-1.9/ |
| `shinn2023reflexion` | **A** | none — NeurIPS 36 (2023), pp. 8634–8652. Caveat only: the official proceedings page lists five authors, omitting Edward Berman; our six-author list matches arXiv v4 and the authors' own BibTeX. | https://arxiv.org/abs/2303.11366 |
| `huang2024selfcorrect` | **A** | none — ICLR 2024, arXiv:2310.01798, seven authors in order. Claim supported verbatim ("LLMs struggle to self-correct their responses without external feedback"). | https://arxiv.org/abs/2310.01798 |
| `song2025introspect` | **A** | none — arXiv comment reads "COLM 2025 camera ready"; Song/Hu/Mahowald correct. Our "at best partial access" is a *weaker* paraphrase than the paper's own "LLMs cannot introspect" — safe. | https://arxiv.org/abs/2503.07513 |
| `binder2024introspection` | **B** | Title and all nine authors in order correct, but the paper was **published at ICLR 2025** (OpenReview `eb5pkwIB5i`) — bib cites only the 2024 preprint. | https://openreview.net/forum?id=eb5pkwIB5i |

---

## Uncited entries in `refs.bib` (spot-checked because they looked synthesised)

None of these are cited in `aaai-v3-7page/main.tex` or `aaai-v4-fullframe/main.tex`.
All were checked anyway; **all resolve to real papers with matching first authors**.

| key | arXiv | verdict |
|---|---|---|
| `jetobench` | 2606.31767 | Real (Etemadi & Su, ETH, 30 Jun 2026). The unusually high sequence number is legitimate. |
| `cleanliness` | 2605.20049 | Real (Trivedi & Schmitt, SonarSource, 19 May 2026). |
| `agentmaint` | 2606.21804 | Real, all seven authors match. |
| `refactorrunaway` | 2605.22526 | Real, all seven authors match. |
| `aidebt` | 2603.28592 | Real, all six authors match. |
| `memdivergence` | 2601.01215 | Real; ICSE-SEIP acceptance confirmed. |
| `dreamfaster` | 2510.15494 | **WRONG YEAR**: v1 is 17 Oct **2025**; only v2 is Apr 2026. `year={2026}` → `year={2025}`. |
| `bigobench` | 2503.15242 | Real, four authors match. |
| `ecoprompt` | 2510.10517 | Real, four authors match. |
| `ackerman2026metacognition` | 2509.21545 | Real; ICLR 2026 acceptance confirmed (arXiv v1 is Sep 2025). |
| `microbench` | — | DOI `10.1145/3196398.3196407` resolves; MSR 2018 pp. 119–130 exact. |
| `perfscope` | — | DOI `10.1145/2568225.2568232` resolves; ICSE 2014 pp. 60–71 exact. |
| `jsperf` | — | DOI `10.1145/2884781.2884829` resolves; ICSE 2016 pp. 61–72 exact. |
| `ralbench` | 2602.03462 | Real; consider expanding `and others` → Pan, Zhang, Liang, Zhu, Liu, Zhang, Zhang. |
| `tictoc` | 2510.23853 | Real (Yize Cheng et al., 27 Oct 2025) — cited only in `paper/main.tex`. |
| `inversescaling-ttc` | 2507.14417 | Real (Gema et al., 19 Jul 2025) — cited only in `paper/main.tex`. |

---

## Must fix before submission

**Nothing must be *removed* for being fabricated — zero fabricated entries.**
Two entries must be removed as **exact duplicates**:

1. **Delete `liu2024evalperf`** — duplicate of `evalperf` (both arXiv:2408.06450). Keep one, with COLM 2024 as the venue.
2. **Delete `chen2026perfbenchvalidity`** — duplicate of `perfbenchaudit` (both arXiv:2607.01211). Keep `perfbenchaudit` (the cited key).

Venue corrections for **published** papers currently cited as preprints (a
reviewer who knows the field will notice these):

3. `livecodebench` → **ICLR 2025**
4. `evalperf` → **COLM 2024**
5. `nofuneval` → **COLM 2024**
6. `gso` → **NeurIPS 2025 Datasets & Benchmarks Track**
7. `jia2025specfix` → **ASE 2025** (IEEE/ACM, doc 11334557)
8. `cemri2025mast` → **NeurIPS 2025 Datasets & Benchmarks Track**
9. `binder2024introspection` → **ICLR 2025**
10. `sweperf` → **ICML 2026** (arXiv comments now say accepted)

Metadata completions (lower urgency):

11. `perfregchanges`: add `doi={10.1109/ICSME.2017.13}` + full ICSME venue string.
12. `wu2025humanevalcomm`: add `volume=34, number=7, articleno=189, pages=1--42`; ACM title uses "LLM **Agents**".
13. `liu2024lostmiddle`: add `doi={10.1162/tacl_a_00638}`.
14. `archcode`: add `pages={13520--13552}`, `doi={10.18653/v1/2024.acl-long.730}`.
15. `dreamfaster` (uncited): `year={2026}` → `year={2025}`.

Prose fixes in `main.tex` (attribution stronger than the source supports):

16. §Performance-oriented evaluation: "…silently introduce regressions~\citep{jinperfbugs,perfregchanges}, **most** of them arising from inefficient use of an existing abstraction rather than from novel code." → soften **"most"** to "frequently"/"a leading cause". Jin et al.'s largest *introduction* category is workload shift (41/109), and Chen & Shang's largest root-cause sub-pattern is new functionality. Cleanest split: attribute "ordinary feature/fix commits silently introduce regressions" to `perfregchanges` and "inefficient use of an existing abstraction" to `jinperfbugs`.
17. §Unstated requirements: "adherence collapses once constraints become abstract or **global**~\citep{duan2025multicodeif}" → "abstract or **multi-level**" (paper's axis is single-level 54.5% → multi-level 18.8%); and "**closes** the gap with multi-turn feedback" → "**narrows**" (63.0% → 83.4%).
18. §Unstated requirements: reorder `\citep{bondarenko2025specgaming,zhong2025impossiblebench}` → `\citep{zhong2025impossiblebench,bondarenko2025specgaming}`. The "specification and verifier disagree" construct is literally ImpossibleBench's design; Bondarenko et al. is chess-objective gaming with no explicit spec/verifier conflict.
19. §Static quality: verify in the SlopCodeBench body that its specifications are "hand-authored Python" — the abstract does not state this (everything else in that sentence checks out).
20. §Related work (optional nuance): NoFunEval's latency/resource-utilization scores are DiffBLEU edit-similarity, not measured speedup; only its PIE-derived runtime-efficiency subset measures execution, and there the paper reports non-functional gains can cost functional correctness.
