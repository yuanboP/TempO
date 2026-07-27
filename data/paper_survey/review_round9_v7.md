# Round 9 — hostile AAAI review of `paper/aaai-v7-submit/main.tex`

Reviewed 2026-07-26 against the 803-line version (mtime 14:43; the file grew by 8
lines mid-review — the new §Setup network-audit paragraph, L343–352, is included).
Line numbers are that version's.

Everything verified in rounds 2–8 was re-checked, not re-reported. **Re-verified
exact and left alone:** every Table-1 cell, WSS, Rot and $N$; $\Ntrials=268$;
rot 41–67%; 0.69–0.90 / 0.27–0.50; 74% of failures; 49-vs-10; six-wider/one-tie;
four-widest-band; 13–63 trials/bar; Luna-ultra 14%; per-task 3/2/8 with 16–27 and
2/25 correct; 47% / 38% clean / 52% recallable over 358; control 5/11 both with
44% and 38%; second wave 22–50%; taxonomy 4/9/4/1 vs blind 4/10/4/0, both 78%,
κ=0.73/0.68, 83%/89%, 7/18 flagged, 8 dropped + 6 frozen = 14; 45 traj / 22 aware
/ median 0.30 / 36% command / 0 unprompted; ladder 2+5, 8+7, 6+6, 9(k2), 10+9,
19-vs-7, 8 improved 0 worsened, exact Wilcoxon p=0.0078→0.008, Holm
0.023/0.031/0.25, 6 flips of which 5 R-in-both, functional 20/26→22/26, sibling
3+5→7; noise floor 0–3 over five unchanged pairs; 21 configs, 4 ever-first,
median interval 16/21, one model 4th and 21st; token medians 6.6k→18.1k = 2.7×,
fail 14.2k vs pass 16.3k; 25 calibration constants identical over 7 tasks ≥5
gradings; 8 of 11 control tasks returned defects; rebuild 5/19 cells and the
rebuilt ranges 36–63% / 0.67–0.92 / 0.29–0.59; 5 languages (redis = C, via
`gcc:14`); 8+2+1+1+1 = 13 cost dimensions; 15+15+11 = 41 admitted.

---

## LETHAL

### L1. The new network-audit paragraph is computed over a pool created by a path bug, and its two numbers come from two different pools. (L343–352)

> *"in 130 of 376 trajectories the agent still fetched upstream source with
> `curl` … Those trials rot **more**, not less---69\% against 47\% within the one
> model family whose CLI does this, Fisher $p{=}0.28$ over the **128
> trajectories** for which we hold both a log and a repaired-epoch verdict"*

Three separate defects, all reproducible in one command each.

**(a) The ratio pair and the $n$ are different pools.** The released
`scripts/network_vs_outcome.py`, run over its own 128-trial pool, prints
`clean rot 46% / fetched rot 64% / Fisher p = 0.259`. The paper's 69%/47% is the
**GPT-5.6-only** 2×2, `clean P9/R8, fetched P4/R9`, $n=33$; its exact Fisher is
0.283, which is where "p=0.28" comes from. So the paper attaches $n=128$ to a
contrast computed on 33 trials (13 vs 17 correct solutions). This is the
pool-substitution defect of rounds 5–8, in a paragraph written after round 8.

**(b) The 128-trial pool is an artifact of a path-parsing bug, and the bug
deletes exactly the family that fetches.** `scripts/trial_verdicts.py` derives
the trial directory as `dirname(dirname(row['log']))`, which is right only when
the log sits at `<trial>/agent/<file>`. For the codex-family scaffold the log is
at `<trial>/agent/sessions/YYYY/MM/DD/rollout-*.jsonl`, so the derived directory
is `<trial>/agent/sessions/2026/07` and no verifier output is found. Resolvable
by model:

| model | path-resolvable |
|---|---|
| claude-fable-5 / opus-5 / opus-4-8 / sonnet-5 | 102 / 103 |
| gpt-5.6-sol | 8 / 91 |
| gpt-5.6-terra | 10 / 91 |
| gpt-5.6-luna | 15 / 91 |

The script's docstring attributes the drop to epoch discipline ("left out rather
than guessed"); it is a path bug. All 130 upstream fetches are GPT-5.6 (sol 54,
terra 46, luna 29) plus a single sonnet trial, so the analysis retains **16 of
130 fetching trials**.

**(c) Corrected, the result is a clean null and the paper is stronger.** Taking
the trial directory as `jobs/<job>/<trial>` with the identical epoch rule
resolves **357** trials — matching the paper's own 358-trial headline pool — and
129 of the 130 fetchers:

| group | P | R | C | rot |
|---|---|---|---|---|
| clean | 101 | 91 | 36 | **47%** |
| fetched | 57 | 49 | 23 | **46%** |

Fisher exact $p = 0.904$ (GPT-5.6 only: 48% vs 47%, $p=0.892$). Fetching the
upstream source changes nothing, on 3× the data and with the confound removed.

**Repair (length-neutral, and it upgrades the claim):**
`Those trials rot no less than the rest---46\% against 47\%, Fisher $p{=}0.90$
over the 357 trajectories for which we hold both a log and a repaired-epoch
verdict---so reading the engineers' fix does not account for the phenomenon…`
Fix `trial_verdicts.py` before release; a reviewer who runs it gets 128 and a
different answer than the paper's.

Related, same paragraph: `network_audit.py` also prints **"invoked a web-search
tool 28 (7.4%)"**, all 28 in the GPT-5.6 family. The sentence directly above says
"the scaffold's web-search tool disabled" and never mentions them. Either the
detector false-positives — in which case the same detector supplies the paper's
130 — or the block leaked. One clause has to say which.

### L2. "Repair … moved one model-tier's measured pass rate from 7% to 53%" reproduces nowhere, and 53% collides with §7. (L317–319)

Recomputed pre-repair (raw verifier output) vs repaired for every scoring job and
every ablation arm. **No cell and no arm moves 7%→53%.** The only 7% in the study
is GPT-5.6 Terra at medium: pass@any over its two waves is 1/13 = 7.7%
pre-repair. Its repaired value is 5/13 = **38%** — exactly what Table 1 prints
for that cell. The largest single-job moves are `terramed-clean` 8%→38%,
`opus48-med-clean19` 15%→38%, `sol-high-clean19` 38%→54%.

Worse, if "one model-tier" is Terra-medium — and it is the only candidate — then
53% contradicts §7's repaired baseline for the *same tier*: 2/13 and 5/13, mean
$\HThreeBase = 27\%$ (L634–635). `review_validity.md` O1 was built on the 53%
figure; the intervention numbers were re-derived after that round, the 53% never
was. It is a stale pre-re-adjudication number sitting in the paragraph whose job
is to prove the audit mattered.

**Repair:** `from 7\% to 38\%` (four characters shorter).

### L3. "The headline pool" names two different sets, 3½ pages apart, and the rot rates disagree by 5 points. (L328 vs L354)

- L328–330: *"Over **the headline pool** rot is 47\% overall, 38\% on the five
  clean tasks and 52\% on the six recallable ones."* → computed over the
  358-trial per-trial pool (`scripts/per_task_headline.py`, verified exact).
- L354: *"**The headline pool** is \Ntrials{} scored trials."* → 268.

Over the 268-cell pool the same quantity is $118/227 = \mathbf{52\%}$, not 47%.
A reviewer who sums Table 1 gets 52% and cannot reconcile it. The long version
(`paper/aaai/main.tex` L630–642, "Which trials are in which pool") named 358
explicitly and stated that the three pools are *not nested*; compression deleted
that paragraph and left the phrase doing double duty. This is the sixth
consecutive round in which the sole surviving defect is pool definition.

**Repair (length-neutral):** L328 → `Over the 358-trial scoring pool rot is
47\%…`. Also L119, Fig. 1 caption: `Every trial, by outcome` → `Every Table-1
verdict, by outcome` (round-8 R8-12, still unapplied) — the bars are the 268-cell
pool.

---

## SERIOUS

### S1. A universal in RQ3 is falsified by a cell the paper itself discloses 70 lines earlier. (L492–494 vs L418–419)

> *"across \Nmodels{} models and **every tier we ran**, no configuration with a
> majority pass rate rots less than a third of its correct solutions"*

L418–419 concedes: *"two further cells sit in the released archive (Claude Fable
5 at xHigh, **P9/R4/C0**)"*. That cell is 9/13 passes — a majority — and rots
$4/13 = \mathbf{31\%}$, below a third. Round 6 (O4) raised this and prescribed
scoping the claim to Table 1; the compression instead widened it to "every tier
we ran". Inside Table 1 the claim holds (minimum 33.3%, Terra-xHigh).

**Repair:** `no configuration in Table~\ref{tab:main} rots less than a third`
(shorter than the current clause).

### S2. Compression turned a methodological commitment into a false assertion. (L762–763)

> *"Per-tier cells rest on 10--13 trials, so no claim here rests on a single
> cell."*

Two problems. (i) It is a non-sequitur: cell size does not entail anything about
which claims rest on single cells. (ii) It is false — RQ1's own exception
(L446–450, "One cell is the exception: a high-effort configuration drives rot to
14% of failures") is a single cell, Luna-ultra, on 1 regression and 6 correctness
failures; the Metrics showpiece (L372–378) rests on two named cell groups. The
long version said the defensible thing: *"we therefore treat per-tier orderings as
trends rather than separated estimates and avoid claims that rest on a single
cell."*

**Repair:** `…rest on 10--13 trials, so per-tier orderings are trends, not
estimates.`

### S3. Three of the four figures are never referenced, the fourth is referenced as a table, and Table 1 has floated past the bibliography.

`grep '\\ref{'`: `fig:schematic` (L226), `tab:ftax` (L551) and `fig:awareness`
(L569) appear in no `\ref` anywhere in the document. Two of the three are
`figure*` full-width floats; together they are roughly a page of a 7-page
submission that the text never points at. `tab:ladder` (L627) labels a **figure**
but L634 calls it `Table~\ref{tab:ladder}`, so it will render "Table $n$" where
$n$ is a figure number.

In the committed `main.pdf` (built 14:36, i.e. before the network paragraph was
added) the consequence is already visible: body runs to p.8, references are p.9,
and **Table 1 — the main result — is alone on p.10, after the bibliography.**

**Repair:** one `(Fig.~\ref{fig:schematic})` in P2/P3, one
`(Fig.~\ref{tab:ftax})` in §6 Findings, one `(Fig.~\ref{fig:awareness})` in the
"Two regularities" sentence; change L634 to `Fig.~\ref{tab:ladder}` and rename the
label. Zero net words.

### S4. Length: the only real compile is 10 pages; the budget script says 4.75.

`pdfinfo main.pdf` → **Pages: 10**. `scripts/page_budget.py` → `aaai-v7-submit …
TOTAL ~4.75p`. That is a factor-2.1 disagreement in the instrument the branch is
being steered by, and the compile is already stale by ~120 words. Round 8
(R8-15) noted no `aaai27.sty` build exists; that is still true, so the 7-page
body cap is untested and the one artifact we have is over it. Nothing else in this
report matters if the paper is desk-rejected for length.

### S5. The compliance analysis silently runs on 15 tasks inside a section that says 13. (L668–672 vs L633)

L633: *"all adjudicated under the repaired oracles on the full \Ntasks{}-task
set"*. L668–671: *"Compliance analysis of the **fifteen** treated trials …
blind in **10/15** … universal-and-immediate (**15/15**)"*. `data/h3_compliance.json`
is the 15 first-wave tasks — the 13 headline tasks **plus `okhttp-alpn` and
`pixijs-justify-spaces`**, the two tasks L756 says are excluded because their
instruments resisted repair. The long version disclosed this in a parenthetical
("the \Ntasks{} headline tasks plus the two frozen ones"); the compression cut
the parenthetical and kept the 15. Every other number in the paragraph is /13 or
/26.

**Repair:** `Compliance analysis of the fifteen first-wave trials (13 headline
plus the two frozen)…`

### S6. Two hedges deleted in compression, each turning a thin number into an overclaim.

**(a) The clean-subset 38% (L329).** Verified over the 358 pool: the five
"clean" tasks are `cement-file-log` (27 correct, 0 rot), `cement-generate-vars`
(16 correct, 0 rot), `composer-search` (2 correct, 2 rot), `crystal` (26, 23) and
`ibis` (27, 12). Two contribute no rot at all and composer contributes 2 of 37
regressions, so 38% rests on **two tasks**. The long version said exactly that
("so the 38\% rests on the remaining two") and flagged it as "the thinnest number
doing the most anti-contamination work". v7 keeps the number and deletes the
disclosure, in the paragraph headed "Contamination is bounded by three
instruments".

**(b) The second wave (L457–461).** *"reproduces the effect under partial
coverage (22--50\% rot across four model configurations)"*. From
`data/r3_second_wave_scores.json`: Sol 2/9 = 22% (n=11 tasks attempted), Terra
3/6 = 50%, Luna 3/6 = 50%, **Grok 2/4 = 50%**. So (i) the lower endpoint is one
model on 9 correct solutions and sits 19 points below the headline floor, and
(ii) one of the "four model configurations" is Grok-4.5, which L422 says is
"excluded from \Ntrials{} and from every range quoted here". The long version
carried the explanation for the gap (stricter audit-informed build, never
subjected to the discriminativeness filter); v7 cut it and kept "reproduces".

### S7. Holm corrects three arms; four are treated. (L631 vs L655)

L631: *"We append one of **four** task-agnostic suffixes"*. L655: *"$p{=}0.023$
after Holm correction across the **three** treated arms"*. The fourth rung (reuse
admonition, 9/13) has one wave and is silently outside the correction family.
Round 8 (R8-14) prescribed "across the three two-wave arms"; unapplied.

**Repair:** `across the three two-wave arms` (same length).

---

## CITATIONS

Our own `data/paper_survey/citation_audit.md` prescribed fixes 16, 17 and 18;
17 and 18 landed (the MultiCodeIF wording, the ImpossibleBench reorder). 16 did
not, and two round-4 items did not either.

### C1. L704–707 overstates Jin et al. and contradicts the paper it cites beside it.

> *"ordinary feature work silently introduces regressions~\citep{perfregchanges},
> **most often** through inefficient use of an existing abstraction **rather than
> novel code**~\citep{jinperfbugs}."*

Jin et al. (PLDI 2012): the largest *introduction* category is workload change
(41/109); API misunderstanding is 31/109 — not "most often", and the paper studies
performance **bugs**, not commits. Chen & Shang (ICSME 2017), the very citation
carrying the first half of the sentence, reports **new functionality** as its
largest root-cause sub-pattern, which is the opposite of "rather than novel code".
Our citation audit prescribed softening "most" to "frequently"; the split of the
two halves across the two citations landed, the softening did not.

**Repair:** `frequently through inefficient use of an existing
abstraction~\citep{jinperfbugs}.` (deletes 4 words)

### C2. L732–733 attributes step attribution to MAST.

> *"Trajectory taxonomies~\citep{cemri2025mast,zhang2025whowhen} annotate
> \emph{failed} runs and attribute a decisive step."*

MAST is a **multi-agent system** failure-mode taxonomy (14 modes / 3 categories);
"which agent, which step" attribution is Who\&When's contribution, and the two
are joined here as if both did it. Round 4 (item 17e) raised this.

**Repair:** `…annotate \emph{failed} runs, one of them attributing a decisive
step.`

### C3. L695–696 mis-describes PIE.

> *"correctness-preserving optimization from a **deliberately slow**
> program~\citep{pie,ecco}"*

PIE's slow programs are real human competitive-programming submissions, not
programs authored to be slow. **Repair:** `an existing slow program`.

### C4. Missing neighbours the compression dropped — all already in `refs.bib`, all cited in the long version.

| key | why a reviewer expects it |
|---|---|
| `nofuneval` (COLM 2024) | *the* canonical "requirements beyond functional correctness" code benchmark, and the source of the concept-hint unlock our ladder generalises to an agentic setting. Its absence beside `robunfr, archcode` at L721 is conspicuous. |
| `formulacode`, `perfoptbench` (2026) | FormulaCode mines 957 real bottlenecks and explicitly measures **regressions**; PERFOPT-Bench is the agentic optimisation benchmark. These are the two papers a reviewer names when asking "isn't this an ablation of an existing perf benchmark?" — and `review_validity.md` O10 predicted exactly that. Dropping them from the "objective is disclosed" list at L698 removes the paper's defence. |
| `failureprocess` (2026) | CLI-agent trajectory anatomy over 1,794 trajectories; the closest neighbour to §6, and it is missing from the "Where a run goes wrong" paragraph. |

Cheapest fix, zero words: append the keys to the existing `\citep` groups at
L694/698 and L721.

---

## SMALLER, BUT EACH ONE IS CHECKABLE IN UNDER A MINUTE

- **L357–358.** *"one model passed 8 of 31 trials under its vendor's CLI and 0 of
  15 on the same tasks under a shared scaffold"* — that model is Grok-4.5, whose
  Table 1 row reads 6 of 36. Two pass counts for one model, no pointer (R8-13,
  unapplied). Append `(a first-wave sweep, not the row of Table~\ref{tab:main})`,
  or delete "on the same tasks".
- **L767 vs L333 / L460.** *"All models are named with their tiers and dates."*
  The control set is "two configurations" and the second wave "four model
  configurations"; none is named. The control jobs are `gpt55-med-ctrl26` and
  `luna-max-ctrl26` — one of them is a model that appears nowhere else in the
  paper.
- **L349.** *"the one model family whose CLI does this"* —
  `data/network_audit.json` records one upstream fetch by `claude-sonnet-5`
  (130 = sol 54 + terra 46 + luna 29 + sonnet 1). Say `essentially one family`.
- **L317, and the header comment L52.** *"456 historical verdicts"* is not
  reproducible: the four regrade maps hold 724 entries, 191 of them `NOCHANGE`,
  resolving to **496** distinct re-adjudicated trial paths (452 on Tier-13 tasks).
  Round 6 asked for a definition; there still is none.
- **L775.** *"5 of its 19 cells"* — Table 1 prints **21** numeric cells above the
  rule plus a pooled Grok row; `rebuild_table1.py`'s `CELLS` omits Luna-high,
  Terra-high and Grok entirely. The concession understates itself.
- **L772–773.** *"Every number in this paper except Table~\ref{tab:main} is
  recomputed from the trial records by those scripts"* — falsified by the 7%→53%
  (L1 above), by "456", by the funnel counts (L299–304), and by the 50 lost
  attempts, none of which any released script produces. Also note
  `verify_paper_numbers.py` still reads `paper/aaai-v3-7page/main.tex`, not this
  branch, so the guard is not guarding the submission.
- **L175–176.** *"how far a model falls is not predicted by where it starts"* is
  an undetectable null at $n=7$: Spearman $\rho = 0.18$ between $w{=}1$ pass rate
  and the $w{=}1 - w{=}0$ drop. Delete the clause (saves 11 words).
- **§6 frame composition (L516–521, L588).** Of the 18 coded trajectories, three
  (`composer-search` at all three tiers) are pure `FAIL(correctness)` and two more
  are mixed; one of those three correctness failures is one of the four F1s. And
  `redis-client-unblock` at max, also an F1, carries the released evidence string
  *"Verdict string ERROR@1800s … frozen ~1500s pre-kill"* — a verifier error the
  Setup says is excluded — **and** records the agent curling upstream
  `networking.c` "(which holds the rax-backed `lookupClientByID`)" while being
  coded F1 = *"never inspected the code containing the efficient mechanism"*. That
  last one is now doubly exposed by the new network paragraph.
  *Constructive:* restricted to the 13 purely-regressed trajectories, F1 = 2 and
  seen-but-unused = **85%**, which is stronger than 78% and removes both
  contaminants from a section titled "Why Do Agents Rot?".
- **L464–473.** The per-task decomposition and *"two more are passed unprompted by
  one or two cells in the whole sweep"* depend on cells Table 1 prints as `--`:
  `composer-search`'s only two correct solutions in the pool are `sol-xhigh-c13v2`
  (in Table 1) and `fable5-xhigh-19` (archived), and `jinja`'s single unprompted
  pass is `fable5-xhigh-19` alone. The caption says the archived cells exist; it
  does not say they are *inside* the pool these sentences are computed over
  (round 6 asked for that sentence).
- **L299–303.** *"roughly 200 showed a qualifying episode … Over 250 episodes were
  individually specified"* reads as specifying more episodes than were found. The
  long version had the plural: "roughly 200 libraries showed qualifying
  episodes". Restore the plural.
- **§6 unit.** `recode_frame_repaired.py` keeps a (task, tier) **cell** only if
  neither of its two runs passed; the paper calls the 18 units "trajectories".
  One word: "cells" or "coded (task, tier) cells".
- **Header comment L1.** The file still opens `BRANCH v6: TIGHT` inside
  `aaai-v7-submit/`, and L48–50 still says values "must be re-derived … before
  submission; current values are from … snapshots 2026-07-21". Comments do not
  render, but they are in the supplementary tarball if the `.tex` ships.

---

## Verdict as this reviewer

The measurement, Table 1, the ladder, the noise-floor discipline and the taxonomy
are publication-grade and I could not break them. **L1 is the finding that would
end the discussion**: a paragraph added after the last review, defending the
benchmark's central validity assumption, whose contrast is computed on a subsample
manufactured by a path bug that removes 88% of exactly the family the paragraph is
about — and which, corrected, gives a cleaner result than the one printed. L2 is a
stale number in the paragraph that exists to prove the audit worked. L3 is the
same pool defect that has been found in six consecutive rounds, reintroduced by
deleting the paragraph that fixed it.

Score as-is: **5 (weak reject)**, recoverable to 7 with L1–L3, S1–S3 and S5, all
of which are length-neutral or length-negative. S4 (10 pages) is not a review
finding, it is a desk-reject risk, and it is the first thing to settle.
