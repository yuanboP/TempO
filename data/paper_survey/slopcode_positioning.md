# SlopCodeBench positioning memo (arXiv 2603.24755)

## 1. Factual summary — do not mis-cite

**Cite v2 only.** Orlanski, Roy, Yun, Shin, Gu, Ge, Adila, Roberts, Sala, Albarghouthi (UW-Madison / WSU / MIT).
v1 25 Mar 2026 (20 problems, 93 checkpoints, best 17.2%, 2.2x verbose); v2 7 May 2026 (36/196, best 14.8%, 2.3x) —
**all numbers below are v2**. GitHub uses a different subtitle ("Measuring Code Erosion Under Iterative Specification
Refinement"); cite the arXiv title.

**(a) Task construction.** 36 problems, 196 checkpoints (3–8 per problem, ~5.4 avg). Problems are **authored by
the paper's authors** in a two-phase process, each reviewed by a second author; "novel tasks or inspired by popular
repositories" — *not mined from real commits*. Specs are behavioral, at a CLI/API boundary, so the benchmark is
"language-agnostic by construction", but **only the Python track is evaluated**. Agent gets **one attempt per
checkpoint**, no turn/cost cap, 2h wall-clock. The **workspace carries forward** but the prior conversation does
**not**. Tests are hidden; no reference implementation is given.

**(b) Metric.** Purely **static analysis of the final artifact**; no runtime, no LLM judge.
- Structural erosion = Σ_f 1[CC(f)>10]·mass(f) / Σ_f mass(f), where mass(f)=CC(f)·√SLOC(f). Radon; CC>10 threshold.
- Verbosity = |AST-Grep flagged ∪ clone lines| / LOC, from **137 hand-written AST-Grep rules** + clone detection.
  Both computed independently of correctness and withheld from the agent.

**(c) Models & headline.** **15 coding agents**, open + closed, native harnesses (not SWE-agent): Opus 4.5/4.6/4.7,
Sonnet 4.6, GPT 5.2 Codex, 5.3 Codex, 5.3 Spark, 5.4, 5.4 Mini, 5.5, Composer 2, GLM 5.1, Kimi K2.5/K2.6, MiniMax M2.7.
No agent solves any problem end-to-end; best (GPT 5.5) = **14.8% strict** (28.1% isolated). Strict = all tests incl.
regressions; ISO = current checkpoint only; CORE = spec-named tests. Erosion rises in **77%** of trajectories,
verbosity in **75.5%**. Vs **473 open-source Python repos** (13,667 sampled commits): agent code **2.3x more verbose,
2.0x more eroded**, accumulating verbosity ~7x and erosion ~5x faster; human repos erode in only 53% of histories.

**(d) Limitations / future work.** No dedicated section. Acknowledged: Python-only eval; two failure modes only; 36
problems. Framed as an "open, community-driven evaluation primitive."

**(e) Overlap claims.** (i) Correctness and quality are **decoupled**: "pass rates can remain stable even as the
underlying code becomes harder to extend." (ii) Prompting: an **anti-slop** prompt and a **plan-first** prompt cut
verbosity 27.5/35.6/32.8% and erosion 45.1/57.6/34.3% on GPT 5.4/5.5/5.3 — but "without affecting degradation rates,"
at +12.1% cost/checkpoint and −2.4pp (anti-slop) / −3.6pp (plan-first) strict pass rate. (iii) Mechanism is asserted,
not analyzed: agents "patch new logic into existing functions rather than distributing it across focused callables."
**No claim about agent self-awareness. No treatment of performance, efficiency, or algorithmic complexity.**

## 2. Differentiation table

| Dimension | SlopCodeBench | RotCodeBench (ours) |
|---|---|---|
| What is measured | Static style proxy (Radon CC concentration + 137 AST rules/clones) on final source | Behavioral cost counted at **runtime** by a deterministic black-box oracle (iteratee invocations, HTTP requests, materializations, regex compiles, topology evaluations) |
| Definition of "bad" | Author-chosen thresholds (CC>10) and hand-written rule set | The **upstream engineers' own merged fix** is ground truth; regression = measurably slower than that fix |
| Code under test | Agent's own greenfield code from author-written specs, Python only | Pre-existing production repos at their pre-refactor commit, **5 languages**, 13 real major-version refactors |
| Harm claim | Explicitly **none** — "pass rates can remain stable"; degradation is inferred maintainability debt | The regression **is** the failure: functionally correct, user-visible cost blowup (Fail-regressed vs Fail-correctness) |
| Unit of analysis | Final artifact only; no reasoning traces; prior conversation not carried forward | Full trajectory taxonomy — 72% of failures occur **after** the efficient mechanism has entered the agent's context |

## 3. Sharpest Related Work sentence (for a hostile reviewer who has read both)

> SlopCodeBench measures a static style proxy — complexity concentration and duplication — on code the agent itself
> wrote from hand-authored specs, and reports that this degradation leaves pass rates intact; RotCodeBench measures a
> behavioral cost that a deterministic black-box oracle counts at runtime in pre-existing multi-language repositories
> against the upstream engineers' own fix, so our failures are observed regressions in what the program *does*, not
> inferred declines in how it *reads*.

## 4. Convergent evidence — cite as corroboration, not competition

1. **Test-passing is an insufficient acceptance signal.** Their decoupling result ("pass rates can remain stable even
   as the underlying code becomes harder to extend") is independent, large-N (15 agents, 196 checkpoints) support for
   the premise that motivates our Fail(regressed) class. Cite it in the introduction as external validation that a
   green test suite hides a defect class — then note our oracle makes that hidden class *measurable and user-visible*.
2. **The defect is agent-specific, not a property of code in general.** Their 473-repo human baseline (agents 2.3x
   verbose / 2.0x eroded, 5–7x faster accumulation; humans erode in 53% vs agents' 77%) is the control we do not run —
   cite wherever a reviewer asks "don't human engineers do this too?"
3. **The deficit is perceptual, not capability-bound.** Their anti-slop prompt cutting erosion up to 57.6% and our
   60-word cost envelope lifting a mid-effort tier 27%→73% independently show a short procedural instruction moves the
   outcome without changing the model. Frame as convergent, and state the difference honestly: they fix the *level*
   but not the *slope*, at a −2.4 to −3.6pp pass-rate cost; we fix the *outcome* within a single task. Do not cite
   them as evidence that prompting "works."

## 5. Subsumption risk and rebuttal

**Risk A — "They already showed agents degrade code and that prompts partly fix it; yours is the performance special
case."** Rebuttal: their own paper states the degradation does not change behavior, so they establish a *stylistic*
regularity with no demonstrated cost to any user; we establish a *behavioral* failure with a magnitude, an oracle, and
a maintainer-authored correct answer. Their good/bad boundary is CC>10 and 137 rules the authors wrote; ours is the
diff the upstream team merged. A failure signal that is unfalsifiable as harm cannot subsume one that is a counter.

**Risk B — "Trajectory taxonomy is just their degradation curve."** Rebuttal: SlopCodeBench analyzes final artifacts
only and discards prior conversation context, so it cannot ask whether the agent had the right mechanism in view when
it chose wrong. Our 72%-after-context result is about *attention*, not output, and has no counterpart in their design.

**Risk C — "Your 27%→73% contradicts their 'guidance does not affect degradation rates.'"** Rebuttal: different
dependent variables. Theirs is the *slope* of a static metric across ~5.4 sequential checkpoints; ours is the *pass
rate* on a single-shot task with a runtime oracle. Their intervention also cost pass rate; ours does not. Put this in
a footnote so no reviewer can frame it as a contradiction.

**Risk D — setting confusion.** Their agents degrade code *they wrote*; ours regress code they *inherited*, with cost hidden inside a reused abstraction — their results say nothing about inherited-abstraction blindness.
