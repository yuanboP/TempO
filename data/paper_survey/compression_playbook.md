# Compression Playbook: fitting benchmark + analysis + intervention into 7 AAAI pages

Sources read (camera-ready PDFs, saved in this dir):
- DOMAINEVAL, AAAI-25 (`domaineval_aaai25.pdf`, ojs 34811): 9 pp total = 7.0 content + 2 refs. No appendix in proceedings.
- TableBench, AAAI-25 (`tablebench_aaai25.pdf`, ojs 34739): 10 pp total = 8.0 content + 2 refs. No appendix in proceedings.
- OSWorld, NeurIPS-24 D&B (`osworld_neurips24.pdf`): 55 pp = 10 main + ~2.5 refs + ~42 appendix.

## 1. Per-paper page budgets (content pages, floats included in section counts)

| Section              | DOMAINEVAL (7.0pp) | TableBench (8.0pp) | OSWorld (10pp) |
|----------------------|--------------------|--------------------|----------------|
| Abstract + title     | 0.5                | 0.4                | 1.0            |
| Intro + contribs     | 1.0                | 1.3                | 1.0            |
| Benchmark constr.    | 2.5 (Figs 2-5)     | 2.0 (Fig2, Tab1-2, Fig3-4) | 4.7 (env §2 + bench §3, Tab1-4, Fig2-4) |
| Method/model (extra) | —                  | 0.9 (TableLLM eqs) | —              |
| Setup + main results | 2.2 (Fig6 hero + Fig7-8 cases) | 2.2 (Tab3 full-page hero + Tab4) | 1.7 (Tab5 hero) |
| Further analysis     | (in results)       | 0.8 (Fig5-6)       | 1.2 (3 wrapfig mini-ablations) |
| Related work         | 0.5 (after expts)  | 0.6 (after expts)  | 0.6            |
| Conclusion (+limits) | 0.3                | 0.3 + Limitations ¶ | 0.3           |
| Main-body floats     | 8 (all "Figures", incl. heatmap results table) | 6 figs + 4 tables | 5 figs + 5 tables |

What lives ONLY in supplementary:
- DOMAINEVAL / TableBench (AAAI proceedings have NO appendix): everything fits main body;
  full data, prompts, annotation guidelines live on GitHub only. One prompt template kept
  in-body as a small figure (DOMAINEVAL Fig4). Case-study error analysis kept in-body but
  compressed to two tiny red/green diff figures (Fig7-8).
- OSWorld appendix (~42pp): A obs/action-space details; B software selection, task sources,
  init-state setup, per-OS eval configs; C agent prompts, hyperparams, SoM implementation,
  runtime & cost; D further analysis — difficulty/feasibility splits, per-OS results,
  qualitative error analysis with trajectory examples, model-vs-model comparison;
  E limitations; F license; G datasheet. Main body keeps only: hero results table with
  human row, 3 mini-ablations, and bold one-sentence findings pointing at App. C/D.

## 2. Recommended 7-page AAAI budget for our paper

| Page | Section (budget) | Floats |
|------|------------------|--------|
| 1.0  | Title + abstract (0.5, contribution-mirrored, with numbers: 13 tasks, rot 25-83%, 7%→57%) + Intro start | Fig1: one task anatomy + a real rot diff (teaser, right column) |
| 1.0-2.0 | Intro + 4 contribution bullets (benchmark / results / taxonomy / intervention) (1.0) | — |
| 2.0-3.75 | Tempo-Bench (1.75): mining funnel, task criteria, oracle-quality methodology (functional gate = judge, perf gate = deterministic) | Fig2: full-width funnel diagram + 13-task roster mini-table IN ONE FLOAT (repo, hidden cost, oracle, ×-factor) |
| 3.75-4.25 | Setup (0.5): models, fixed scaffold, tiers, pass@any | — |
| 4.25-5.5  | Main results (1.25): bold-claim paragraphs | Tab1 HERO: 7 models × tiers, pass% + regressed%, color scale, mean col |
| 5.5-6.5   | Mechanism taxonomy (1.0): 4 classes, n=32 coded | Fig3: taxonomy schematic + class distribution, one combined float; ONE code-diff exemplar max |
| 6.5-7.25  | Intervention ladder (0.75→trim to 7.0): rungs × awareness/remediation deltas; 7%→57% headline | Tab2: ladder results; 60-word prompt as small boxed figure |
| 7.25-7.75 | Related work (0.5, AFTER experiments): SlopCodeBench=foresight vs ours=self-awareness; prior-bench checkmark row folded into Fig2 roster | — |
| 7.75-8.0  | Conclusion + limitations (0.25) | — |

Over-budget by ~0.5pp → cut by: second exemplar diff → appendix; oracle audit protocol
details → appendix (keep 1 paragraph + forward ref); ladder keeps only best + control rungs.

Supplementary (arXiv/GitHub; AAAI proceedings won't carry it): full 13-task roster with
provenance & GT-audit verdicts; oracle calibration, epoch notes, timing-gate self-calibration;
full intervention prompt texts (all rungs); per-task × per-model outcome matrix; 32-mechanism
coding rubric + inter-rater; scaffold-confound & single-sample variance analysis; post-cutoff
control group (11 tasks); example trajectories; datasheet + license.

## 3. Three compression tricks (with examples)

1. One hero table carries the whole results section. TableBench Tab3 is a FULL PAGE:
   34 models × 4 categories × 3 methods with a Human Performance top row — then "Category
   Analysis" and "Reasoning Methods Analysis" are just text paragraphs pointing into it.
   OSWorld Tab5 does the same (4 input settings × models × 5 task categories + human row).
   DOMAINEVAL renders its results table AS a figure (Fig6): two stacked Pass@1/Pass@5
   heatmaps with color-scaled Mean and Std columns, so bias claims need no extra plot.
   → Our move: one table with pass% and regressed% per tier, color scale; human/none rows.

2. Combined multi-panel floats + wrapfigures. DOMAINEVAL Fig2 merges the pipeline diagram
   WITH the per-domain repo/method/count statistics table into a single full-width float
   (construction narrative + dataset stats in one shot). OSWorld's §5 runs three
   ablations (resolution, history length, window perturbation) each as a ~40%-width
   wrapfigure beside a bold-sentence finding paragraph — 3 experiments in 1.2 pages.
   → Our move: funnel + roster in one float; taxonomy schematic + distribution in one float.

3. Related work demoted and de-duplicated; findings as bold sentences. All three papers
   put Related Work AFTER experiments at 0.5-0.6pp of pure positioning, because the
   comparison-to-prior-benchmarks job is done earlier by a checkmark/comparison table
   (TableBench Tab2, OSWorld Tab4) that doubles as related work. Results subsections are
   headed by full bolded claim sentences ("LLMs and VLMs are still far from being digital
   agents on real computers.") and the abstract mirrors the contribution bullets verbatim
   with the headline numbers — no space wasted restating findings.
