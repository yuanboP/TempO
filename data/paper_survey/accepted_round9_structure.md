# Round 9 — Structural anatomy of accepted small-scale agent benchmarks (page/word/float budgets)

Scope: **structure only** (section sequence, words per section, float roles, what got cut).
Content moves are already covered in `accepted_agent_benchmarks.md`, `accepted_round2.md`,
`reviewer_failure_modes.md`; nothing is repeated here.

**Method.** Every number below is measured, not recalled: camera-ready PDFs downloaded,
`pdftotext -raw` for per-section word counts, `pdftotext -layout` with column splitting for
caption lengths and reference-page occupancy. Scripts in `/tmp/psurvey/` (`analyze.py`,
`secwords.py`, `caps.py`, `refcount2.py`). Word counts include in-float text (table cells,
caption text) unless marked "prose".

**Deliberate selection**: 4 papers in **AAAI two-column style** (our exact geometry and
7-page rule) + 4 in ACL/ICML two-column at comparable scale. All are small-team, single-benchmark,
10–220 tasks, a handful of models, one mechanism analysis. No SWE-bench-scale or consortium papers.

---

## 0. The corpus at a glance

| # | Paper | Venue (verified) | N tasks | Body pp. | Body words | Floats (fig+tab) | words/float | Abstract words | Refs | Ref pages |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **CO-Bench** | AAAI-26, Tech Track (ojs 40596) | 36 problems | **7** | 4,615 | 9 (7+2) | **513** | 136 | ~63 | 1.75 |
| 2 | **CTFTiny / CTFJudge** ("Towards Effective Offensive Security LLM Agents") | AAAI-26, Tech Track 35, pp.29660–68 (ojs 40210) | 50 CTFs | **7** | 4,391 | 13 (12+1) | **338** | 165 | ~23 | 0.85 |
| 3 | **DOMAINEVAL** | AAAI-25 (ojs 34811) | 6 domains / 2.4k | **7** | 5,185 | 8 (8+0) | **648** | 194 | ~31 | 1.05 |
| 4 | **TableBench** | AAAI-25 (ojs 34739) | 886 q / 20k train | **8** | 5,328 | 12 (6+6) | **444** | 158 | ~53 | 2.0 |
| 5 | **CVE-Bench** | ICML 2025 **Spotlight**, PMLR 267:79850–67 | 40 CVEs | 9 | 6,185 | 9 (4+5) | **687** | 147 | ~44 | 2.2 (+9pp appx) |
| 6 | **CRMArena** | NAACL 2025 Long, pp.3830–50 | **9 tasks** | 9 | 5,882 | 11 (6+5) | **535** | 221 | ~29 | 1.5 (+12pp appx) |
| 7 | **Collab-Overcooked** | EMNLP 2025 Main, pp.4922–51 | 30 tasks | 9 | 5,661 | 8 (6+2) | **708** | 187 | ~41 | 1.5 (+21pp appx) |
| 8 | **OCTOBENCH** | ACL 2026 Long, pp.5958–78 | 217 tasks | 9 | 5,094 | 12 (4+8) | **424** | 140 | ~47 | 2.0 (+13pp appx) |
| — | **OURS (aaai-v7-submit)** | — | 13 | **7.35 + orphan** | 5,728 | **5 in body** (+1 stranded on p.10) | **1,146** | **318** | 28 | 0.8 |

Median across the 8: **body words 5,423 · floats 10 · words/float 524 · abstract 162 · refs ~42**.
AAAI-only median: **body words 4,900 · floats 10.5 · words/float 479 · abstract 162 · refs ~42**.

---

## 1. Per-paper dissection

### 1. CO-Bench — AAAI-26 (Sun, Feng, Li, Yang; CMU, 4 authors)
**9 pp total = 7 body + 2 refs. No appendix (AAAI proceedings carry none).**

*Section sequence + prose budget:*

| Section | ~Words | Note |
|---|---|---|
| Abstract | 136 | one paragraph |
| `Code — https://github.com/...` | 1 line | **under the abstract on p.1** — this is the whole reproducibility apparatus |
| Introduction (+ short CO background/formalism) | ~1,073 | includes Eq. 1–3 and an `LLM Agents` formalism block (138 w) |
| CO-Bench → Data Curation (`Problem Selection` / `Data Annotation` / `Evaluation Framework` / `Designing Classical Solver Baselines`) | 581 | run-in bold paragraph heads, no numbering |
| Evaluation Metrics (`Valid Solution` / `Above Classical` / `Survival Rate`) | 306 | |
| Experimental Setup (`Benchmarked Methods` 386 / `Implementation Details` 386) | 772 | |
| Main Results | 264 | subsection heads are **bold claim sentences** ("Direct generation performance is limited.", "Agent performance varies widely.") |
| Agents Error Analysis | 117 | narrates Fig 4 only |
| Performance over Iteration Steps | 257 | |
| Comparison to Neural Solvers | 212 | external-instrument check |
| Solution Analysis | 153 | |
| **Related Work** (2 tagged ¶) | 380 | **AFTER results** |
| Conclusion | 133 | |

*Floats (9), by job:* Fig 1 = schematic overview (p.1, in-column) · Tab 1 = **prior-benchmark comparison table** (doubles as Related Work) · Fig 2 = environment/pipeline schematic · **Fig 3 = headline result** (3 metrics × ~20 systems) · Fig 4 = error-mode distribution (mechanism) · Fig 5 = score-vs-iteration (ablation) · Fig 6 = one trajectory case study · Tab 2 = external baselines (neural solvers) · Fig 7 = solution-type distribution.
Caption lengths: 9, 18, 18, 32, 32, 34, 43, 44, 69 → **median 32 words, max 69**.

*Absent from the body entirely:* Limitations, Ethics, reproducibility statement, contamination,
**any statistical test or CI**, annotation agreement, per-task tables, prompts. All → GitHub.

*Abstract, first two sentences (verbatim):*
> "Although LLM-based agents have attracted significant attention in domains such as software engineering and machine learning research, their role in advancing combinatorial optimization (CO) remains relatively underexplored. This gap underscores the need for a deeper understanding of their potential in tackling structured, constraint-intensive problems—a pursuit currently limited by the absence of comprehensive benchmarks for systematic investigation."

---

### 2. CTFTiny / CTFJudge — AAAI-26 (Shao, Rani et al.; NYU + NYUAD + IITK, 4 institutions)
**9 pp = 7 body + Ethics/Ack (p.8 top) + ~1 p refs.** Closest structural analogue to us: a small
curated benchmark **plus** a judge instrument **plus** a hyperparameter/ablation study.

| Section | ~Words |
|---|---|
| Abstract | 165 |
| `Code — …` / `Datasets — …` / **`Extended version — https://arxiv.org/abs/2508.05674`** | 3 lines on p.1 |
| Introduction | 602 |
| **Related Work** (`LLM Agents for Offensive Security` / `CTF Benchmarks` / `LLM as a Judge`) | 362 | **§2, early** |
| Method → `CTFTiny Benchmark` 394 · `CTFJudge Agent` 196 · `CTF Competency Index (CCI)` 195 | 785 |
| Experiment Setup (`Metrics` 173 / `Model Selection` 130 / `Hyperparameter Selection` 47) | 350 |
| Results → `Baseline Results on CTFTiny` | 924 |
| `Impact of Hyperparameters` | 537 |
| `Failure Analysis` | 255 |
| **Limitations and Future Work** | 213 |
| Conclusion | 116 |
| Ethics Statement + Acknowledgements | ~200 (top of p.8, before refs) |

*Floats (13 — the highest density in the corpus, 12 figures + 1 table):* Fig 1 schematic ·
Fig 2 difficulty distribution · Fig 3 judge-architecture schematic · **Fig 4 headline** (solves by
model × difficulty) · Fig 5 CCI by model (secondary headline) · Tab 1 numeric leaderboard ·
Fig 6/7 CCI on **one success and one failure** (qualitative exhibits) · Fig 8 category-wise CCI ·
**Fig 9/10/11 = three separate small ablations** (temperature / top-p / max-tokens) ·
Fig 12 failure-mode taxonomy bar.
Caption lengths: 7, 8, 9, 9, 14, 15, 15, 15, 15, 18, 18, 23 → **median 15 words, max 23.**

*The load-bearing omission:* this paper **introduces an LLM-as-a-judge (CTFJudge) and reports
zero human-agreement statistics in the body** — no κ, no exact-match, no annotator count. It was
accepted at AAAI-26 anyway. Also absent: contamination, significance tests, per-task tables.

*Abstract, first two sentences (verbatim):*
> "Recent advances in LLM agentic systems have improved the automation of offensive security tasks, particularly for Capture the Flag (CTF) challenges. We systematically investigate the key factors that drive agent success and provide a detailed recipe for building effective LLM-based offensive security agents."

---

### 3. DOMAINEVAL — AAAI-25
**9 pp = 7 body + 1.05 pp refs (31 entries).** Page budget already in `compression_playbook.md`;
new here: **8 floats, all typeset as figures, zero `table` environments.**
Fig 1 exemplars · Fig 2 construction pipeline **merged with the per-domain statistics table in one
float** · Fig 3 subject examples · Fig 4 prompt template (the *only* prompt in the paper) ·
Fig 5 LoC distribution · **Fig 6 = headline results rendered as a two-panel Pass@1/Pass@5 heatmap
with colour-scaled Mean/Std columns** · Fig 7/8 = two error case studies as tiny red/green diffs.
Captions: 13, 14, 16, 22, 24, 25, 36, 46 → **median 23, max 46.**
Related Work is **after** experiments (p.7). **No Limitations section. No Ethics. No repro statement.**

> "Code benchmarks such as HumanEval are widely adopted to evaluate capabilities of Large Language Models (LLMs), providing insights into their strengths and weaknesses. However, current benchmarks primarily exercise LLMs' capability on common coding tasks (e.g., bubble sort, greatest common divisor), leaving domain-specific coding tasks (e.g., computation, system, cryptography) unexplored."

---

### 4. TableBench — AAAI-25
**10 pp = 8 body + 2.0 pp refs (53 entries — the full AAAI reference allowance, exactly used).**
12 floats. Hero = **Tab 3, a full-page results table** (34 models × 4 categories × 3 methods with a
Human row); "Category Analysis" and "Reasoning Methods Analysis" are pure prose pointing into it.
Tab 2 = prior-dataset comparison (does the Related Work job). Tab 4 = evaluation-consistency check
(their only instrument-validity float). Fig 5 = parsing-ratio ablation, Fig 6 = data efficiency.
Captions: 3, 6, 7, 7, 9, 17, 21, 35, 82 (Tab 1 data statistics) → **median 17, max 82.**
Related Work after experiments; a short **Limitations ¶ on p.8**; no repro statement; no contamination.

> "Recent advancements in large language models (LLMs) have markedly enhanced the interpretation and processing of tabular data, introducing previously unimaginable capabilities. Despite these achievements, LLMs still encounter significant challenges when applied in industrial scenarios, particularly due to the increased complexity of reasoning required with real-world tabular data, underscoring a notable disparity between academic benchmarks and practical applications."

---

### 5. CVE-Bench — ICML 2025 Spotlight (PMLR 267:79850–79867)
**18 pp = 9 body + 2.2 refs + ~7 appendix (A–F).** 40 tasks.

| Section | ~Words |
|---|---|
| Abstract | 147 |
| 1. Introduction | 975 |
| 2. Background (= Related Work, early) | 409 |
| 3.1 Overview | 289 |
| **3.2 Task Specification** | 961 (the biggest single block — the 8 attack targets) |
| 3.3 Benchmark Construction | 457 (4 numbered admission criteria) |
| **3.4 Task Example** | 452 (one worked WordPress CVE, end to end) |
| 4.1 Settings | 290 |
| 4.2 Results | 660 |
| **4.3 Case Studies** | 1,195 (two numbered step-by-step agent traces) |
| 5. Discussion — with run-in bold `Limitations.` and `Conclusion.` paragraphs | 149 total |
| Impact Statement | 95 |

*Floats (9):* Fig 1 sandbox schematic · Tab 1 benchmark comparison · Tab 2/3 dataset distributions ·
Fig 2 pipeline · Tab 4 **per-task USD cost** · **Fig 3 headline success rates** · Fig 4 exploit
distribution · **Tab 5 failure-mode frequency (mechanism)**.
Captions 11–37 words, median 21.
**Contamination appears only in Appendix B.4** (they keep reproduction details private). No
significance test, no CI, no annotator agreement in the body.

> "Large language model (LLM) agents are increasingly capable of autonomously conducting cyberattacks, posing significant threats to existing applications. This growing risk highlights the urgent need for a real-world benchmark to evaluate the ability of LLM agents to exploit web application vulnerabilities."

---

### 6. CRMArena — NAACL 2025 Long (**9 expert-designed tasks** — the smallest N in the corpus)
**21 pp = 9 body + Ethics/Limitations/refs + 12 pp appendix.**

| Section | ~Words |
|---|---|
| Abstract | 221 |
| 1 Introduction | 883 |
| 2.1 Tasks | 656 |
| **2.2 Sandbox Environment** | 1,117 |
| 2.3 Query Instance Generation | 358 |
| 2.4 Tools: APIs and Functions | 309 |
| **2.5 Expert Study** | 271 ← construct validity, *in the body*, as a benchmark subsection |
| 3.1 Experimental Settings | 419 |
| 3.2 Results | 648 |
| 3.3 Discussions (question-headed) | 514 |
| 4 Related Work | **244** (after results) |
| 5 Conclusion | 101 |
| 6 Ethical Considerations | 226 |
| **7 Limitations** | **58 words** |

*Floats (11):* Fig 1 contribution overview · **Tab 1 prior-benchmark comparison with an
"Expert Validation" column** · Fig 2 the nine tasks · Fig 3 latent-variable examples ·
Fig 4 expert-study result · **Tab 2 headline** · Tab 3 cost · **Tab 4 function-removal ablation** ·
Fig 5 consistency across frameworks. Captions 7–60, median 21.
N=9 is never defended in words; it is defended by the **expert study float** and by the
comparison table's validation column.

> "Customer Relationship Management (CRM) systems are vital for modern enterprises, providing a foundation for managing customer interactions and data. Integrating AI agents into CRM systems can automate routine processes and enhance personalized service."

---

### 7. Collab-Overcooked — EMNLP 2025 Main
**30 pp = 9 body + Limitations (206 w) + Ethics (84 w) + refs + 21 pp appendix.**
Intro 859 · **Related Work §2 early, 311** · formalism §3 (984) · benchmark §4 (1,019) ·
**§5.3 Results and Analysis = 1,530 words** (over half the experimental section) · §5.4 Future
Challenges 112 · Conclusion **67**.
Only 8 floats — the leanest float budget, and correspondingly the **worst words/float (708)**.
Tab 1 benchmark comparison · Fig 1 schematic · **Tab 2 headline (13 LLMs)** · Fig 2 task-complexity
stats · Fig 3 performance curves · **Fig 4 human ceiling** · **Fig 5 mechanism (7B vs 72B)**.
All p-values live in the appendix; the body has none.

> "Large Language Models (LLMs) based agent systems have made great strides in real-world applications beyond traditional NLP tasks. This paper proposes a new LLM-based Multi-Agent System (LLM-MAS) benchmark, Collab-Overcooked, built on the popular Overcooked-AI game with more applicable and challenging tasks in interactive environments."

---

### 8. OCTOBENCH — ACL 2026 Long (closest topical analogue: agentic coding, scaffolds, checklists)
**21 pp = 9 body + Limitations 121 w + refs + 13 pp appendix.**
Abstract 140 · Intro 872 · **Related Work §2 early, 309** · 3.1 Datasets 857 · 3.2 Automatic
Evaluation 260 · 3.3 Metrics 181 · 4 Experiments 237 · 4.1 Setup **67** · 4.2 Main Results 559 ·
**4.3 Analysis 926** · Conclusion 132 · Limitations 121.
*Floats (12), table-heavy:* Tab 1 statistics (p.1) · Fig 1 schematic · Fig 2 construction pipeline ·
**Tab 2 headline** · Tab 3 · Tab 4 conflict resolution · **Tab 5 = the intervention** (error-feedback
injection) · Fig 3 ISR vs turns · **Fig 4 rank stability across 3 judge models** ·
**Tab 6 human–LLM agreement: exact match + Cohen's κ (91.0/0.811 human–human, 79.0/0.580 and
81.5/0.63 human–judge)**. Captions 9–41, median 26.
**This is the only paper in the corpus with an annotation-reliability statistic in the body**, and it
is the model for how to land a mediocre κ (anchor human–human first, then one unhedged clause).

> "Modern coding scaffolds turn LLMs into capable software agents, but their ability to follow scaffold-specified instructions remains under-examined, especially when constraints are heterogeneous and persist across interactions. To fill this gap, we introduce OCTOBENCH, which benchmarks scaffold-aware instruction following in repository-grounded agentic coding."

---

## 2. Cross-paper placement table — where things actually live

| Item | In body? | Detail |
|---|---|---|
| **Related Work** | 8/8, but position splits 4/4 | Early (§2): CTF, CVE-Bench(as "Background"), Collab, OctoBench. After results: CO-Bench, DOMAINEVAL, TableBench, CRMArena. **AAAI: 3 of 4 put it late.** Budget 244–380 w, **median 311**. |
| **Limitations** | 6/8 | **Absent in CO-Bench and DOMAINEVAL (both AAAI).** CTF 213 w; TableBench 1 ¶; CVE-Bench a run-in `Limitations.` ¶ inside Discussion; CRMArena **58 w**; Collab 206 w; OctoBench 121 w. In ACL venues it is free (uncounted page); **in AAAI it costs body pages and 2 of 4 simply skipped it.** |
| **Reproducibility statement** | **0/8** | AAAI papers replace it with a `Code — URL` / `Datasets — URL` / `Extended version — arXiv URL` block of 1–3 lines **under the abstract on page 1**. Nobody spends a paragraph on it. |
| **Contamination / leakage** | **0/8 in body** | CVE-Bench mentions it once, in Appendix B.4. The other seven never use the word. |
| **Statistical testing (p-values, CIs)** | **0/4 AAAI**, 1/4 ACL-family (OctoBench: ±std over 3 judges, no p-values) | Collab's correlations with p-values are appendix-only. **No paper in this corpus runs a between-model significance test in the body.** |
| **Annotation / judge reliability** | **1/8** | Only OctoBench (Tab 6, κ + exact match, 2 experts, ~200 rubrics). CRMArena substitutes an expert-realism study (§2.5). **CTF ships an LLM judge with no agreement number at all.** |
| **Worked single example** | 6/8 | CVE-Bench §3.4 (452 w), CO-Bench Fig 6, DOMAINEVAL Fig 1/3, TableBench Fig 1, CRMArena Fig 3, OctoBench Fig 1. Usually a *float*, not prose. |
| **Prior-benchmark comparison table** | 6/8 | CO-Bench Tab 1, TableBench Tab 2, CVE-Bench Tab 1, CRMArena Tab 1, Collab Tab 1, OctoBench Tab 1. It is what lets Related Work stay under 400 words. |
| **Cost / $ per task** | 3/8 | CVE-Bench Tab 4, CRMArena Tab 3, CO-Bench (time in Tab 2). |
| **Appendix** | **0/4 AAAI**, 4/4 ACL/ICML (7–21 pp) | AAAI proceedings carry no appendix: those four papers are fully self-contained in 7–8 pages and push everything else to GitHub or an arXiv "extended version" **cited on page 1**. |

---

## 3. Answers to the four questions

### Q1 — Which sections are load-bearing at 7 pages, and which are optional *in practice*

**Load-bearing (8/8, never omitted, never below the stated floor):**
1. **Introduction, 600–1,000 w** (median 872). Nobody went below 602.
2. **Benchmark construction**, 750–2,200 w. The single largest block in 6 of 8 papers.
3. **Experimental setup**, 300–780 w — but OctoBench's `4.1 Setup` is **67 words**, so this compresses to almost nothing if the rest is in a float or appendix.
4. **Main results, 550–950 w, narrating one hero float.**
5. **An analysis/mechanism section, 250–1,530 w**, always with its own float (error taxonomy, case study, or per-condition table).
6. **Related Work, ~310 w** — but see below, it can be halved if a comparison table exists.
7. **Conclusion, 67–133 w** (median 116). Nobody exceeds 133.

**Optional in practice, with counts:**
- **Limitations: skippable at AAAI (2 of 4 AAAI papers have none).** Where present, 58–213 w. CRMArena's is 58 words and it was a NAACL long-paper accept.
- **Reproducibility statement: 0/8. Delete it.** Replace with a page-1 URL block.
- **Contamination: 0/8 in body.** (Note: our round-1 conclusion was "lead with contamination as a differentiator". Round 9 does not contradict that — it says the *cost* should be one or two sentences plus the control-set number, not a paragraph. Nobody else spends body words here, so a single sentence already dominates the field.)
- **Statistical testing: 0/8 in body.** Our Wilcoxon p=0.008 is above the accepted bar; keeping it is cheap (one parenthetical) but expanding it is not required.
- **Annotation agreement: 1/8.** κ=0.67 belongs in one clause or a float footnote, not a subsection.
- **Formal task definition / equations: 4/8.** CO-Bench, CVE-Bench, Collab, and we have one. TableBench, DOMAINEVAL, CTF, CRMArena have none and were accepted.
- **Ethics/Impact: 5/8**, but only required at ICML/ACL. AAAI-27 has a separate checklist field.
- **Second qualitative exhibit: 0/8 has more than 2.**

### Q2 — Body-words-per-float at this scale

Measured: **338, 424, 444, 513, 535, 648, 687, 708. Median 524. AAAI-only median 479.**
Nothing in the corpus exceeds **710**.

**Ours: 5,728 body words / 5 in-body floats = 1,146 — 2.2× the median and 60% above the worst
paper in the corpus.** Counting the stranded Table 1: 955, still worst-in-class.

The accepted operating point is **~500 words per float and 9–13 floats in 7–9 pages.** For a
7-page AAAI body the target is **4,600–4,900 words across 8–10 floats**. Note the mechanism: these
papers are not more verbose per float, they are *less* verbose *and* more floated — CTF fits 13
floats into 7 pages by making 8 of them small in-column plots with 15-word captions.

Practical implication: we do not need more figures so much as **shorter text and shorter captions**.
Going from 5 to 7 in-body floats at 4,800 words gives 686 w/float — inside the accepted band at
the CVE-Bench/Collab end. Adding an 8th (the prior-benchmark comparison table) would put us at 600.

### Q3 — Reference counts and reference pages in AAAI style

Measured directly on AAAI 10pt two-column camera-ready PDFs:

| Paper | Entries | Ref words | Ref pages |
|---|---|---|---|
| CTFTiny (AAAI-26) | ~23 | 770 | 0.85 |
| DOMAINEVAL (AAAI-25) | ~31 | 949 | 1.05 |
| TableBench (AAAI-25) | ~53 | 1,810 | 2.00 |
| CO-Bench (AAAI-26) | ~63 | 1,582 | 1.75 |
| **OURS** | **28** | **733** | **0.80** |

**Calibration: one AAAI reference page ≈ 900–950 words ≈ 30–33 entries** (mean entry 28–31 words
with full author lists). The AAAI-27 2-page reference allowance therefore holds **~60–65 references**.

**We are not over on references. We are at 28 entries / 0.8 page and have roughly 1.2 pages —
about 35 more citations — of unused allowance.** The "2.5 pages of references" reading is an
artifact: our references end mid-page 9, and **page 10 contains Table 1**, which LaTeX flushed past
the bibliography because the float (12 rows + a **291-word caption**) is taller than a single
column. That is a hard AAAI-27 violation (technical content beyond page 7), not a reference problem.

Corollary worth acting on: the citation budget is free. Reviewer failure mode #3 ("None of this
literature has been acknowledged") is cheap to close — we can add 20–30 references at zero page cost.

### Q4 — What to cut, ranked by reviewer risk of cutting (ascending)

Measured deficit. Content currently occupies **7 pages + 318 words on p.8 (≈0.35 pp) + Table 1
stranded on p.10 (≈0.4–0.5 pp) ≈ 7.85 pages of technical content.** Target 7.00.
**Must free ≈ 800–900 word-equivalents (≈0.9 page at ~920 words/AAAI page).**

Our caption total is **637 words across 6 floats (106 avg)**. The eight accepted papers:
**median caption 15–32 words; total caption budget 184–296 words across 8–13 floats.** Captions
alone are ~380 words over the accepted bar — i.e. **roughly half the required cut lives in captions.**

| # | Cut | Saves (w-equiv) | Risk | One-line justification |
|---|---|---|---|---|
| 1 | **Table 1 caption 291 → 40 w**; caveats become a `Scoring caveats.` run-in paragraph in §Setup or the appendix | ~250 | **none** | Accepted AAAI-26 table captions are 15–69 w (median 32); the 291-word caption is also the direct cause of the float being flushed to p.10, so this cut fixes the hard page violation at the same time. |
| 2 | **Fig 1 caption 102 → 35 w and Fig 4 caption 115 → 35 w** | ~147 | **none** | Every comparator keeps figure captions ≤46 w (CTF median 15); explanation belongs in the 250-word Results subsection that narrates the float. |
| 3 | **Delete §Discussion ¶1** ("Review that gates agent output on tests… sixty procedural words rather than a larger thinking budget") | ~50 | **none** | It is a verbatim restatement of the Conclusion's second half; no comparator states its headline claim three times. |
| 4 | **Abstract 318 → 180 w** | ~140 | very low | Ours is the longest of 9 by 44%; corpus range 136–221, median 162 — and CO-Bench (136) and OctoBench (140) are the two most structurally similar papers. |
| 5 | **Reproducibility ¶ 180 → 25 w**, keep one sentence + a page-1 `Code/Data — URL` block | ~155 | low | **0 of 8 accepted papers has an in-body reproducibility statement**; AAAI-27 moves the checklist to a separate submission field, so this is duplicated content. Retain the "Table 1 rebuild reproduces 5 of 19 cells" clause in one subordinate clause — deleting it entirely is the only part that carries honesty risk. |
| 6 | **Conclusion 150 → 110 w** | ~40 | low | Corpus range 67–133 (median 116); ours is longest and its last three sentences are rhetorical rather than load-bearing. |
| 7 | **Related Work 447 → 300 w**: collapse ¶4 (knowing–doing genealogy) to two sentences, keep the SlopCodeBench delta intact | ~147 | low–medium | Corpus median 311 w and 6 of 8 offload the comparison job to a prior-benchmark table; the *only* irreplaceable sentence is the foresight-vs-self-awareness distinction, which stays. |
| 8 | **WSS-weight discussion** (the "Terra leads Sol by three tasks … 0.4615 both" paragraph, ~110 w) → 1 sentence + appendix | ~90 | low–medium | No comparator justifies its metric weight in the body; TableBench puts its evaluation-consistency check in a 17-word-caption table instead. Cut only if items 1–7 leave us short. |
| 9 | **Search-leak audit in §Setup** (the `curl` / 130-of-376 / Fisher p=0.28 passage, ~120 w) → 35 w + appendix pointer | ~85 | medium | Pre-empts documented reviewer objection #6 (contamination); keep the headline "69% vs 47%, so leakage does not explain it" and drop the mechanism narrative. Hold in reserve. |
| 10 | **Contamination block in §Instrument Validity, 130 → 45 w** | ~85 | medium | 0/8 comparators discuss contamination in the body at all, so one sentence still dominates the field — but our post-cutoff control set is a stated differentiator, so keep the control-set number and move the recallability split to the appendix. Hold in reserve. |
| 11 | **Scaffold-confound passage in §Setup, ~70 → 30 w** | ~40 | medium–high | Reviewer failure mode #4 killed two ICLR submissions; keep the "8/31 vs 0/15" number verbatim, cut only the narrative around it. |
| 12 | **§Instrument Validity oracle-repair paragraph (7%→53%, six defect classes)** | — | **do not cut** | This is reviewer objection #2 (oracle validity), the one ACs mark "not addressed"; it is also the single place where we exceed every paper in the corpus. |

**Items 1–7 alone free ≈ 929 word-equivalents ≈ 1.01 pages** — enough to land at 7.0 pages *with*
Table 1 back in the body, without touching items 8–12.

Two structural moves that cost nothing and buy back reviewer credit with the freed space:
- Move the `Code / Data / Trajectories — URL` block to **page 1 under the abstract** (CO-Bench and CTF both do this; CTF also lists an arXiv "Extended version" there, which is how an AAAI paper legitimately owns a 20-page appendix).
- If a 0.15-page sliver remains, spend it on a **prior-benchmark comparison table** (6 of 8 papers have one) rather than on prose; it lets Related Work drop below 300 words safely and directly answers the "just X with a different prompt" objection.
