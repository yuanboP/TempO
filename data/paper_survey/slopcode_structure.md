# SlopCodeBench (arXiv:2603.24755v2) — structural template

Source: `arxiv.org/pdf/2603.24755v2` — 26 pp; **body = pp. 1–10 top**, refs 10–15, appendix 16–26.
NeurIPS-style single column, 396pt text width — **every float is full text width**.

## 1. Section skeleton (prose words, floats excluded)

| # | Heading | ~Words | Contains |
|---|---|---|---|
| — | Abstract | 210 | One paragraph; ends on the headline number. |
| 1 | Introduction | 690 | Motivation → 4 gaps in prior iterative benches → benchmark → **4 numbered contributions**. |
| 2 | SlopCodeBench (preamble) | 190 | 1-para roadmap + boxed running example `code_search` (5 checkpoints). |
| 2.1 | Design Principles | 310 | **3** principles (no internal interfaces / no visible tests / black-box). |
| 2.2 | Task Formulation | 300 | Eq. 1 recurrence + `Problem Construction.` (authoring, 2-phase review). |
| 2.3 | Measuring Code Quality | 640 | `Structural erosion.` (Eq. 2–3), `Verbosity.` (Eq. 4), `Alternative Metrics.` |
| 2.4 | Evaluating Solutions | 190 | 4 test categories, STRICT/ISO/CORE defs, crash handling. |
| 3 | Iterative Evaluation (preamble) | 375 | **RQ1–RQ4 each stated with its answer inline**, then `Setup.` + 5-phase binning. |
| 3.1–3.4 | Solve rates stagnate / trajectories accumulate / vs. repo histories / prompting still degrades | 175, 170, 240, 200 | One float narrated per subsection: Tab 1+Fig 2; Fig 3 + one exhibit pointer; 473-repo panel (2.3×/2.0×, pre/post-2024); anti-slop vs plan-first. |
| 4 | **Related Work** | 240 | **AFTER results, before Conclusion**; 3 tagged paragraphs, ~4 sentences each. |
| 5 | Conclusion | 155 | Restates the four findings. |

**Body ≈ 3,870 words.** No Limitations/Ethics/Reproducibility statement; "limitation" appears **zero times**.

## 2. Float inventory (body)

| Float | p. | Type | Size | Shows |
|---|---|---|---|---|
| Fig 1 | 2 | **Schematic** (3-panel pipeline w/ inline diff code + hidden-score strip) | full width, ~39% of page | The whole benchmark loop in one picture. |
| Tab 1 | 6 | Results table | full width, ~41% of page | 15 models × 9 cols (Strict/Iso/Core/Partial, $/ckpt, net $, min/ckpt, erosion, verbosity). **The leaderboard.** |
| Fig 2 / Fig 3 | 7 | Data plots (2 / 4 panels) | full width, ~27% / ~32% | Solve rate + cost by phase; erosion+verbosity vs progress, 6 models. |
| Fig 4 / Tab 2 | 8 | Data plot (95% CI) / small table | full width, ~21% / ~24% | Agents vs 473 human repos by star tier; HEAD values (6 rows). |
| Fig 5 / Tab 3 | 9 | Data plot (3×2) / table w/ deltas | full width, ~25% / ~28% | Prompt ablation curves; 3 models × 3 prompts, lift in parens, color-coded. |

**8 body floats: 5 figures + 3 tables. Floats ≈ 26% of body area; pp. 6–9 are ~50% float.**
**Zero example boxes, listings, prompt text or task tables in the body** — all 10 listings (specs,
eroded-code exhibits, all 3 prompts) and the per-task tables are in the appendix.

## 3. Text/float balance

≈3,870 body words / 8 floats = **~484 words per float**. Every §3 subsection is ≤240 words and exists only
to narrate one float.

## 4. What they DELIBERATELY omit from the body ← the important part

| Thing | Status in SlopCodeBench |
|---|---|
| Oracle/grader methodology | **4 bullets + 3 sentences** (§2.4). No harness internals, normalization rules, or judge. |
| Contamination analysis of *their own* benchmark | **Absent entirely.** The word appears once, in Related Work, as a *criticism of someone else*. Their construction (hand-authored) makes it moot — that is the whole point. |
| Inter-annotator / inter-coder agreement | **Absent.** Author review is **one sentence**: "reviewed by at least one author other than its drafter." No κ, no counts. |
| Significance testing / variance | **Absent.** No p-values; CIs only in one figure caption. ± in tables is plain SD, never discussed. |
| Pool definitions (473 repos, star tiers, n, sampling, drop rules) | **Appendix D.1.** Body gets 2 sentences. |
| Metric sensitivity (CC cutoff 8/10/12, size term) | **Appendix B.3** + Table 6. Body just asserts "cutoff of 10 following Radon." |
| Per-task tables | **Appendix A**, Tables 4–5 — and they are *design-decision descriptions*, not per-task results. **No per-task result decomposition anywhere.** |
| Failure taxonomy / error analysis | **Absent as a section.** Mechanism asserted in one clause ("agents patch new logic into existing functions") + a 3-sentence exhibit narrated from an appendix listing. |
| Verbatim prompts; env/harness/reasoning-effort config | **Appendix C** (Listings 8–10, Table 7). Body: "Additional setup details are found in Appendix C." |
| Limitations / threats to validity | **Absent entirely.** Python-only is a half-sentence inside a design principle ("We evaluate only on Python due to cost."). |
| Noise floor / rank intervals / repeated runs | **Absent.** One run per model; Table 1 says "best just-solve run." Only 4 numbered equations in the whole paper. |

## 5. Their first two pages

- **p1:** title + 10 authors + 3 affiliations (~45w) → **abstract, 210 words, one paragraph** → §1 →
  **167 words of intro prose**, page ends. No float on page 1.
- **p2:** **Figure 1 sits at the very top**, ~39% of the page — full-width schematic of the checkpoint loop
  with real diff snippets and a "HIDDEN FROM AGENT" score strip. The reader hits the architecture picture
  after **167 words**. Remaining ~409 words: "prior work severs accumulation" paragraph, one-paragraph
  benchmark description, **contribution items 1–2** (3–4 spill to p3). §2 starts on p3.

## 6. The single hardest-working sentence

> "Using human-built workspaces and historically realized evolution paths means the agent never pays the
> cost of its own early design decisions."
It converts their biggest apparent weakness (hand-authored, non-mined tasks) into a *necessity* and
disqualifies every SWE-bench-lineage competitor in one clause. 24 words, replacing a Related Work section.

---

# WHAT WE MUST DELETE

Ours ≈7,500 body words / 6 floats = **1,250 w/float**. Theirs 3,870 / 8 = 484. Cut ~3,000 words **and** add
floats. Ruthlessly:

1. **Kill "Evaluating the Evaluation" (~800–1,000w).** Oracle auditing, six-disease taxonomy,
   contamination/memorization bounding, discriminativeness — SlopCodeBench spends **zero body words** on
   any of these. Whole subsection → appendix; leave **three sentences** in §2 (oracle guarantee,
   post-cutoff control result, pointer). Single biggest win.
2. **Kill the Mechanism section as prose (~900w → ~200w + 1 figure).** Their mechanism claim is one clause
   plus an appendix pointer. Delete coding protocol and inter-coder agreement **entirely from the body**;
   exhibits → appendix; render the 4-class taxonomy as **a stacked-bar figure**, narrate in 150 words,
   demote to a §Results subsection.
3. **Kill the Ablations apparatus (~900w → ~250w + 1 table).** Verbatim prompt → appendix (they put all 3
   in Appendix C). Significance tests → gone, they run none. Compliance analysis → appendix. Keep one
   Table-3-style table (rows = ladder rungs, cells = value with (delta), color-coded); ladder becomes a
   200-word Results subsection.
4. **Kill Experimental Setup as a section (~800w → ~250w).** Pool definitions → appendix (theirs: D.1).
   Metric formalism → ≤2 inline equations in §2. Configuration → one `Setup.` **paragraph** in Results
   ending "Additional setup details are in Appendix C."
5. **Compress Results (~900w → ~450w).** RQ statements *with their answers* in a preamble block (RQ1–RQ4,
   ~90w each). Per-task decomposition → appendix. Noise floor and rank intervals → **one sentence each or
   delete**; they report neither.
6. **Discussion/Limitations/Reproducibility (~600w → ~150w Conclusion).** They have **no** Limitations and
   **no** Reproducibility statement. Keep 2 limitation sentences; the rest is reviewer bait we volunteer.
7. **Related Work (~500w → ~240w), moved AFTER Results.** Three tagged paragraphs, ~4 sentences each; long
   comparisons → "Extended Related Work" appendix (their Appendix E).
8. **Intro (~900w → ~700w)**, and put **Figure 1 (task/oracle schematic) at the top of page 2** after ~170
   words of prose. We do not have that figure; it is mandatory.

**Float target: 8 body floats.** Add (a) the page-2 architecture schematic, (b) a taxonomy stacked-bar,
(c) a rot-vs-pass-rate scatter. Every §Results subsection narrates exactly one float, under 250 words.
