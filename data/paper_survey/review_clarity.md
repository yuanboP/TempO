# AAAI Review — Writing Quality: "Correct but Rotten"

Reviewer role: clarity, flow, and craft only. Line numbers refer to `paper/aaai/main.tex`.

Overall: the prose is unusually strong for a benchmark paper — the framing ladder
(explicit/implicit halves of the contract) is memorable, and several sentences land
hard ("reasoning does not fail on the constraint, it never reaches it"). But the
paper is over-compressed: three sections are single wall paragraphs, the worst
sentences run 50–60 words, one headline number (7%) is reused for two different
phenomena, and Table 1 is never cited in the body. All fixable at the sentence level.

---

## 1. Paragraphs that read as compressed bullet-lists

### 1a. The entire Results section is one paragraph (lines 422–450)

**Quote:** "We organize results around three questions. **RQ1: When agents fail,
what do they lose...** The constraint. **Rot dominates the failure surface:** ...
**RQ2: Is rot idiosyncratic to one model family?** No. ... **RQ3: Does scaling
reasoning effort cure it?** No. ..."

**Diagnosis:** Three research questions, three answers, and a token-budget analysis
are fused into a single ~280-word paragraph with six bolded run-in headers. A
skimming reviewer cannot find where RQ2 ends and RQ3 begins. The one-word answers
("The constraint." / "No." / "No.") are a nice device but they are buried mid-paragraph
where they lose their punch.

**Rewrite:** Split into three `\paragraph{}` blocks:

```latex
\paragraph{RQ1: When agents fail, what do they lose---the feature or the
constraint?} The constraint. Regressed solutions outnumber correctness
failures for every model (30\% vs.\ 11\% of trials for the model with the
most samples, A2), and the regressed share of failures \emph{rises} with
reasoning effort: added budget purchases functional correctness while
leaving the hidden constraint untouched.

\paragraph{RQ2: Is rot idiosyncratic to one model family?} No. Every model
rots \RotLo{}--\RotHi{} of its correct solutions across three providers
(Table~\ref{tab:main}); the family with the best rot rate (41\%) still
loses two of every five correct solutions.

\paragraph{RQ3: Does scaling reasoning effort cure it?} No. Mitigation is
inefficient and non-monotonic (Fig.~\ref{fig:erosion}): ... [rest unchanged]
```

### 1b. The cost-envelope paragraph (lines 524–543)

**Quote:** "A \emph{cost-envelope self-oracle}---before implementing, write down
the realistic workload scale and a budget for the expensive operations; after
implementing, walk the hot path once against that budget---reaches \textbf{9/15
and 8/15} against a \HThreeBase{} baseline: \HThreePass{} mean, roughly double
what the $4\times$ reasoning-budget increase achieves, including one task no
unprompted tier of any variant ever passed."

**Diagnosis:** ~60 words; the intervention definition, two results, a comparison,
and a superlative are stacked in one sentence with an em-dash parenthetical of
26 words separating subject from verb. This is the paper's C4 headline result and
it arrives unreadable.

**Rewrite:**
```latex
The intervention that works is a \emph{cost-envelope self-oracle}: before
implementing, write down the realistic workload scale and a budget for the
expensive operations; after implementing, walk the hot path once against
that budget. This sixty-word suffix reaches \textbf{9/15 and 8/15} against
a \HThreeBase{} baseline---a \HThreePass{} mean, roughly double what the
$4\times$ reasoning-budget increase buys---and rescues one task that no
unprompted tier of any variant ever passed.
```

And the follow-on 50-word sentence ("Trajectory analysis of all fifteen treated
trials shows full compliance, first cost-awareness moving from...") should become
three sentences:
```latex
All fifteen treated trajectories comply with the instruction. First
cost-awareness moves from rare and late (blind in 10/15; median position
22\% of the trajectory) to universal and immediate (15/15; median 1\%).
Decisively, all six residual failures fail \emph{with} quantitatively
correct budgets: the instruction restores awareness, not capability.
```

### 1c. "Three further filters" paragraph (lines 330–346)

**Diagnosis:** Discriminativeness, three contamination instruments, and the
ground-truth audit — five distinct ideas in one paragraph with bolded run-ins,
including the paper's entire anti-memorization defense. The contamination material
deserves its own `\paragraph{Contamination.}` because it is the first objection
every reviewer will raise; hiding it as the middle third of a filter list makes it
findable only by close reading.

**Rewrite (structure):** promote to `\paragraph{Discriminativeness.}`,
`\paragraph{Contamination.}`, `\paragraph{Ground-truth audit.}` with the existing
text redistributed; no new words needed.

### 1d. Limitations (lines 578–595)

**Diagnosis:** Seven unrelated limitations stapled into one paragraph with
semicolons. Acceptable at AAAI page pressure, but at minimum break after
"...marked." (dataset-size limitations) and after "...appear." (coding-coverage
limitations) into three shorter paragraphs. No rewrite needed beyond paragraph
breaks; the sentences themselves are fine.

---

## 2. Terms used before definition

### 2a. "the two references" (P3, line 241) before careful/naive exist

**Quote:** "fall back to wall time only with a $\geq 5\times$ separation between
the two references and the threshold"

**Diagnosis:** *careful* and *naive* references are defined in §3.2 (line 270–274),
one subsection *after* P3 uses "the two references" — a reader hits an unresolved
definite article.

**Rewrite:** "...only with a $\geq 5\times$ separation between the threshold and
each of the two reference implementations (an efficient and a naive one;
Sec.~\ref{sec:anatomy}), to absorb environment noise."

### 2b. "epoch" (first at line 327) never defined

**Quote:** "all numbers in this paper are from the repaired epoch, and verdicts
from different oracle versions are never mixed."

**Diagnosis:** "Epoch" is project-internal jargon. It also appears undefined in the
Table 1 caption ("repaired-oracle epoch"), Fig. 2 caption, §7 ("pre-repair epoch;
internally consistent"), and Limitations. The table caption is likely the *first*
place a skimmer meets it.

**Rewrite (insert before the quoted clause, line 327):** "We call the grading
regimes before and after this repair the \emph{pre-repair} and \emph{repaired}
oracle epochs. All headline numbers are from the repaired epoch; verdicts from
different epochs are never mixed, and the one experiment run pre-repair
(Sec.~\ref{sec:ablations}) is compared only within its own epoch."

### 2c. Tier labels Med./High/xHigh/Max never introduced

**Diagnosis:** §4 says "up to five reasoning-effort tiers" but the labels appear
for the first time as Table 1 column headers, and "five" vs. the table's four
columns is itself a mismatch a reviewer will circle.

**Rewrite (§4, line 358):** "...at up to four provider-exposed reasoning-effort
settings, which we label Med., High, xHigh, and Max (Table~\ref{tab:main}); not
every provider exposes every setting."

### 2d. "P3" cited in Related Work (line 187) before §3.1

**Quote:** "PERFOPT-Bench's critique of raw-speedup scoring supports our
counting-oracle design (P3)."

**Rewrite:** "...supports our counting-oracle design (design principle P3,
Sec.~\ref{sec:principles})."

### 2e. "WSS" — defined in §4 but opaque in Table 1

**Diagnosis:** WSS is properly defined in the Metrics paragraph (line 369), but
Table 1 floats at the top of the *following* page/section and its caption re-uses
the acronym plus "half credit" without the formula. Fine — but the caption's
"pooled over tiers" for Rot is doing quiet load-bearing work (the WSS columns are
per-tier, Rot is not) and should say so more loudly.

**Rewrite (caption):** "...\emph{Rot} = share of functionally correct solutions
graded \textsc{Fail(regressed)}, pooled over all of that model's tiers (per-tier
rot appears in Fig.~\ref{fig:erosion})."

### 2f. Verdict-set naming drift: three-way vs. four-way, VerrErr vs. verifier-error

**Quote (P3, line 235):** "Verdicts are deterministic and three-way." vs.
**(line 264):** "$\Omega(y) \in \{\textsc{Pass}, \textsc{Reg}, \textsc{CorrFail},
\textsc{VerrErr}\}$" vs. **(line 362):** "excluded as \textsc{verifier-error}".

**Diagnosis:** The same verdict space is three-way in P3, four-way in §3.2, and
the fourth outcome is spelled two different ways ("VerrErr" reads as a typo).

**Rewrite (P3):** "Verdicts are deterministic and three-way:
\textsc{Pass(efficient)}, \textsc{Fail(regressed)}, or \textsc{Fail(correctness)};
a fourth administrative outcome, \textsc{VerifErr}, marks trials lost to
infrastructure and is excluded from every rate (Sec.~\ref{sec:setup})." Then use
\textsc{VerifErr} at lines 265 and 362.

---

## 3. Abstract information ordering

The artifact IS clear by sentence 3 ("We present RotCodeBench, a benchmark of 13
tasks...") — good. Two problems remain:

### 3a. The pivotal sentence buries its claim inside an em-dash sandwich

**Quote (lines 73–76):** "The failure is not a coding-skill deficit---a sixty-word
procedural instruction that makes the cost constraint explicit lifts the weakest
tier from \HThreeBase{} to \HThreePass{} (replicated)---but a blindness to costs
hidden in reused abstractions."

**Diagnosis:** 40 words; "not X --- [20-word evidence] --- but Y" forces the reader
to hold the negation open across the entire parenthetical. Also "(replicated)" is
cryptic and "lifts the weakest tier" omits the metric (pass rate). And "tier" here
leans on "reasoning-effort tiers" two sentences earlier — acceptable but tight.

**Rewrite:** "The failure is a blindness to costs hidden in reused abstractions,
not a coding-skill deficit: a sixty-word procedural instruction that makes the
cost constraint explicit lifts the weakest tier's pass rate from \HThreeBase{} to
\HThreePass{}, replicated across two independent waves."

### 3b. The penultimate sentence compresses three findings into one semicolon chain

**Quote (lines 79–82):** "Stronger reasoning mitigates rot inefficiently and no
tier eliminates it; declaratively informing the model about itself changes
nothing, while the procedural instruction restores awareness but not capability."

**Rewrite:** "Scaling reasoning effort mitigates rot inefficiently, and no tier
eliminates it. Declarative self-knowledge is inert; only procedure restores
awareness---and awareness, not capability, is what was missing."

### 3c. Missing from the abstract: the contamination defense

One clause buys enormous reviewer goodwill. After "ground truth is the engineers'
own fix," add: "an 11-task control set mined from post-cutoff commits bounds
memorization."

---

## 4. Section transitions

### 4a. §2 → §3: Related Work ends cold

**Diagnosis:** §2 ends on the taxonomy comparison; §3 opens directly with "Four
decisions define the benchmark." No stitch.

**Rewrite (open §3.1):** "\bench{} is built to occupy exactly the gap above:
performance-silent instructions, runtime verdicts, real refactors. Four decisions
define it; each closes a standard validity hole."

### 4b. §6 → §7: the strongest missing transition in the paper

**Diagnosis:** §6 ends on the ratchet-tests observation; §7 opens with a
`\paragraph` about suffixes. But §7 is the *causal test* of §6's diagnosis — the
paper never says so, and the "Attribution synthesis" paragraph that does connect
them arrives at the *end* of §7, too late for a skimmer.

**Rewrite (open §7, before the first paragraph):** "The taxonomy says the
mechanism is usually seen but discounted. If that diagnosis is right, a cheap
verbal intervention that forces the cost question should recover much of the gap,
while more thinking and more self-knowledge should not. This section runs exactly
that test."

### 4c. §4 → §5: adequate but the three RQs deserve one preview sentence

**Rewrite (end of §4 or start of §5):** "We ask three questions: what is lost
when agents fail (RQ1), whether rot is family-specific (RQ2), and whether
reasoning effort cures it (RQ3)."

---

## 5. Float references

### 5a. **Table 1 is never referenced in the body.** (Highest-priority mechanical fix.)

`\ref{tab:main}` appears nowhere outside the table's own label. The main results
table of the paper is orphaned; under AAAI style this can even trigger a
"table not mentioned" desk comment.

**Rewrite:** In RQ2 (line 431): "every model rots \RotLo{}--\RotHi{} of its
correct solutions across three providers (Table~\ref{tab:main})".

### 5b. Fig. 1 (funnel) is a `figure*` that lands on page ~3 above text that only
explains it mid-paragraph; acceptable. Fig. 2 (erosion) is referenced at first
relevant sentence (line 436); good.

### 5c. Table 1 caption defines Rot and WSS but not "Best" or "$N$".

**Rewrite (caption addition):** "\emph{Best} = best per-tier WSS; $N$ = scored
trials pooled over tiers."

---

## 6. Redundancy

### 6a. 7%→57% appears three times (abstract 75, intro 132, ablations 535) — that
count is *fine* (tell-them-three-times), but line 327 creates a genuine collision:

**Quote (line 327):** "raised one model-tier's measured pass rate from
\HThreeBase{} to 53\%"

**Diagnosis:** The same macro (7%) anchors two different stories: (i) oracle
*repair* moved a tier 7%→53%, and (ii) the cost-envelope *intervention* moved a
tier 7%→57%. A careful reviewer will ask: "if fixing your grader already gives
53%, what is the intervention's 57% worth?" The answer (the intervention comparison
is within the pre-repair epoch, both arms graded identically) exists in a
parenthetical at line 528 but the two numbers are never disambiguated side by side.
This is the paper's single most dangerous writing defect.

**Rewrite (line 327):** "repairing the diseases re-adjudicated 395 historical
verdicts and, for one model-tier, raised the \emph{measured} pass rate from
\HThreeBase{} to 53\% without any change to the agent's outputs---the earlier
number was an instrument artifact. (The intervention experiment of
Sec.~\ref{sec:ablations} compares treated and untreated arms under the
\emph{same} pre-repair oracle, so its \HThreeBase{}$\rightarrow$\HThreePass{}
contrast is unaffected.)"

### 6b. "Never spontaneous" is stated three times with the same evidence

Lines 446–448 (RQ3), 516–517 (Findings), and implicitly 539–541 (ablations).
The §5 instance pre-narrates §6's finding in nearly identical words.

**Rewrite (line 446–448, compress):** "When awareness does surface at higher
tiers, it arrives late and is always externally triggered, never spontaneous
(Sec.~\ref{sec:mechanism})." Keep the full "median 22%, triggered by something
just read, 22/22" statement only in §6.

### 6c. Intro paragraph 5 (lines 136–147) duplicates §6's findings including exact counts

F1=9, F2=10, F3=11, F4=2 and 72% appear verbatim in both places. The intro should
tease, not pre-publish, the mechanism section.

**Rewrite (intro, lines 143–147):** "Across 32 coded failing trajectories, pure
retrieval failures are the minority: in 72\% of failures the agent had read or
even probed the mechanism and declined to use it. The taxonomy separates
agent-level retrieval failures from model-level decision preferences, and each
class implies a different remedy (Sec.~\ref{sec:mechanism})."

---

## 7. Sentences over 40 words (worst offenders; rewrites for the top four)

1. **Line 535 (60 words)** — cost-envelope sentence. Rewrite in §1b above.
2. **Line 311–315 (~50 words):** "Independent adversarial audit and repair, and a
   final end-to-end smoke test in the production harness (where the careful
   reference must pass), admitted 41 tasks in total: the 13-task headline set, a
   15-task second wave, and the 11-task post-cutoff control set---an end-to-end
   admission rate under 1\% of surveyed repositories."
   **Rewrite:** "Surviving builds then pass independent adversarial audit and
   repair, and finally an end-to-end smoke test in the production harness in
   which the careful reference must pass. The funnel admits 41 tasks---the
   \Ntasks{}-task headline set, a \NtasksNew{}-task second wave, and the
   \NtasksControl{}-task post-cutoff control set---under 1\% of surveyed
   repositories."
3. **Lines 489–494 (~55 words):** "an LLM coder assigns F2/F3/F4 and must cite the
   supporting evidence by trajectory item number; reasoning chains are exposed
   only as summary titles on our scaffolds, so the coder also draws on messages,
   command arguments, and final diffs, and 36\% of first awareness signals were
   in fact found in command arguments rather than any text."
   **Rewrite:** "An LLM coder assigns F2/F3/F4 and must cite supporting evidence
   by trajectory item number. Because our scaffolds expose reasoning chains only
   as summary titles, the coder also draws on messages, command arguments, and
   final diffs; 36\% of first awareness signals were in fact found in command
   arguments rather than in any text."
4. **Lines 511–515, F4 exhibit (~45 words):** "the agent probes
   \texttt{splitter.relate(line)} itself, names the relation matrix as ``the
   distinction,'' then appends a third public predicate to the existing chain
   instead of restructuring around the one call it just made---three graded
   evaluations where one sufficed."
   **Rewrite:** "the agent probes \texttt{splitter.relate(line)} itself and names
   the relation matrix as ``the distinction.'' It then appends a third public
   predicate to the existing chain instead of restructuring around the call it
   just made: three graded evaluations where one sufficed."

Also over 40 words but acceptable as-is (single clean idea): lines 62–67
(abstract task description), 440–444 (budget-consumption sentence), 340–344
(post-cutoff control sentence).

---

## 8. Missing forward-references for skimmers

- **Intro, line 127 ("The headline phenomenon is stark"):** no mention that
  memorization is controlled. Add: "(a post-cutoff control set rules out
  memorization as the explanation; Sec.~\ref{sec:quality})."
- **Intro, line 116 ("13 tasks"):** a small-N alarm with no defusal until §3.3.
  Add after "real major-version refactors": "(13 headline tasks, plus a 15-task
  second wave and an 11-task post-cutoff control; Sec.~\ref{sec:quality})."
- **§4, line 361 ("291 re-adjudicated trials"):** "re-adjudicated" is
  unexplained here. Add "(Sec.~\ref{sec:quality})".
- **§7, line 528 ("pre-repair epoch; internally consistent"):** add
  "(Sec.~\ref{sec:quality})" so the epoch parenthetical resolves.
- **Metrics paragraph (line 369):** WSS's half-credit choice would benefit from
  "(sensitivity to the ½ weight in Appendix)" — if such an analysis exists; if
  not, expect a reviewer to ask.

---

## 9. Does the conclusion add anything?

Mostly no — sentences 1–2 restate the abstract. The only new content is the final
clause, which is genuinely good: "Fixing it likely requires training or steering
signals for constraints nobody states---because in real codebases, nobody states
them." Keep that closer; earn it by adding one concrete, non-restated implication.

**Rewrite (full conclusion):**
"Frontier coding agents pass the explicit half of the software-evolution contract
and systematically fail the implicit half: given only a feature request, they
produce correct solutions that rot the system's performance in
\RotLo{}--\RotHi{} of cases, despite having read the very mechanisms they fail to
reuse. \bench{} makes this failure measurable; the mechanism analysis locates it
in the model's decision chain rather than its toolchain. Two practical
consequences follow. For deployment, a sixty-word procedural self-check recovers
most of the gap today and costs nothing. For training, the target is a
decision-level prior, not a skill: models must learn to treat existing code as a
statement of constraints---because in real codebases, nobody states them."

---

## 10. Title

Current: *"Correct but Rotten: Measuring and Explaining Coding Agents' Blindness
to Implicit Performance Constraints"*. The hook ("Correct but Rotten") is
excellent. The subtitle is the weak half: "Measuring and Explaining" is generic
methods-verb filler, and "Blindness to Implicit Performance Constraints" is
abstract-noun soup (three prenominal modifiers).

Three alternatives:

1. **"Correct but Rotten: Coding Agents Silently Degrade Performance During
   Ordinary Feature Work"** — keeps the hook, replaces method-verbs with the
   phenomenon; "silently" and "ordinary" carry the performance-silent design.
2. **"Seen but Not Used: Why Coding Agents Break the Performance Contracts Nobody
   States"** — leads with the mechanism finding (72%), which is the paper's
   deepest contribution; "nobody states" echoes the conclusion's best line.
3. **"RotCodeBench: Measuring Performance Rot When the Prompt Never Mentions
   Performance"** — benchmark-forward for discoverability; the paradox clause
   ("never mentions performance") communicates P2 instantly.

---

## Minor craft notes (no rewrites needed)

- Line 428 "best-sampled model" is ambiguous (most trials? best score?); say
  "the model with the most trials (A2)".
- Related Work cites SWE-bench, SWE-Perf, RobuNFR/ArchCode, but LiveCodeBench,
  Terminal-Bench/Harbor, GSO, FormulaCode, PERFOPT-Bench, SlopCodeBench, and
  Failure-as-a-Process are all uncited name-drops. Add \citep for each or a
  footnote explaining anonymity constraints.
- Line 302: "deliberately lossy--- quality" has a stray space after the em-dash
  (line break inside the dash); same pattern at line 444 ("constraints---\n
  argument") and 608 ("states---\nbecause") — harmless in LaTeX but check PDF.
- "sixty-word" (abstract, intro) vs. "60词" style consistency: fine, but the
  ablation section never actually states the word count of the winning suffix —
  the "sixty words" claim is only ever asserted elsewhere; add it in §7 where
  the suffix is defined.
- Appendix is mostly \todo{}s; for submission either cut the stubs or the
  "released for audit" claims that point at them will read as unsupported.
