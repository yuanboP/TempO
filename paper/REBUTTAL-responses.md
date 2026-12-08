# AAAI-27 #46290 — author responses

Rules from the OpenReview form: one response per review. Editable until the deadline.
No file uploads. No links of any kind — a link gets the paper rejected.

Post early. Reviewers see each response at once. They also see later edits. Editing is
the only second round AAAI gives.

Style: short sentences, at most one subordinate clause each.

---

## → AjSf (6) — post first. The only realistic 6→7.

We thank the reviewer for a generous and careful reading, and especially for pressing
on generalization. That question is the right one to put to a 17-task set, and it sent
us back to the held-out data below.

**Generalization beyond the 17 tasks.** We ran the same pipeline forward. It produced a
held-out set of 14 further mined tasks. These took no part in any design decision. They
pass the same two-reference calibration: careful graded efficient, naive graded
cost-gap. Seven of the eight models cover both sets. All seven rot more on the held-out
tasks.

  Claude Opus 5 17% → 79%. Claude Sonnet 5 27% → 92%. GPT-5.6 Terra 37% → 72%.
  Claude Fable 5 44% → 66%. Grok-4.5 48% → 74%. GPT-5.6 Sol 49% → 64%.
  GPT-5.6 Luna 63% → 68%. The range moves from 17–63% to 64–92%.

This bears on selection bias too. Admission requires that some model fail the task. If
that inflated the rate, the held-out set should look milder. It looks worse. The scored
17 are the conservative end.

We present this as a validity check, not as a larger benchmark. These tasks pass the
calibration gate. They have not passed the full admission protocol.

**What the contribution is.** The 17 tasks are one instance. The transferable part is
the pattern and the protocol that isolates it: a performance-silent request, evidence
left in the pre-change repository, a black-box cost oracle, calibration against two
references and the upstream fix. The held-out set is that protocol run again. That is
why we read the result as a recurring failure mode rather than a property of these
repositories. We will foreground the protocol.

**Why the budget is not inferred from the pre-change code.** This is a question we are
glad to be asked, because the answer is the finding itself. The evidence is there to
read. Agents reach the relevant mechanism in 147 of
148 cost-gap runs. Only 2 connect it to cost. The limit is not access. It is treating
the pre-change behaviour as a constraint. Recovering the invariant automatically is the
study this motivates. Our ablation hands the invariant over instead. We will say so.

**Scope.** The reviewer is right to raise this. The construct covers runtime and
resource cost only. Maintainability,
security and architectural consistency are implicit requirements of the same kind. The
method reaches them only where a black-box oracle can be built. We have not shown that.

[sources: held-out = cal_results.py discriminating() ∩ mined_beyond17; 147/148 = Sec. 6]

---

## → YBPX (5) — five questions, five answers. Most likely 5→6.

We thank the reviewer for questions precise enough to answer directly. Four have exact
answers. The fifth is our error, and we are grateful it was caught.

**1. Contract evidence on new paths.** "Regression" was the wrong word. We will say
*contract violation* and report new-path and old-path tasks separately. The claim is
not that the path was cheaper before. The repository fixes how this class of work is
done, and the engineers who shipped this feature paid the lower cost.

*redis CLIENT UNBLOCK.* The pre-change `linkClient()` keeps `client_list_node`. Its
comment reads: "this way removing the client in unlinkClient() will not require a
linear scan, but just a constant time operation." The invariant is stated in the code.
Upstream adds a radix index, so lookup by id stays constant. The common agent solution
walks `server.clients` — the scan that comment exists to prevent. Median cost is 31x.

*crystal codec lookup (Fig. 2b).* The pre-change code already walks every codec.
Upstream builds the map inside that walk, adding no traversal. 19 of 21 correct
solutions re-scan per lookup, a median 55x. In both cases the upstream fix proves the
added work is not inherent to the feature. A per-task table goes in the camera-ready.

**2. How the intervention sentences were built.** The reviewer is right that this needs
stating precisely. Each names the invariant the upstream fix preserves. None names a
mechanism, metric, file or API (Sec. 7). The agent still locates the code and chooses
an implementation. Three results argue against reading them as recipes. No already-efficient run became a
cost gap (0/45). Rot falls to 8%, not to 0. The correctness cost is equal on both sides
of the split, 20% against 16% (Fisher p=0.78). We accept that the ablation shows
elicitation, not recognition alone, and will state that weaker claim.

**3. Aggregating rather than pooling.** Both conclusions survive. By model ladder, 6 of
8 improve with effort (p=0.125). By configuration, the intervention improves 6 of 6
(Fig. 6). The direction holds. We claim no ladder-level significance.

**4. Second-gate agreement.** The reviewer is right that 100% is the first gate. On 129 blind
recodes the four-way code agrees 90%, Cohen's kappa 0.65.

**5. The 11-task audit.** The arithmetic could not work as written, and the fault is
ours: "passes 5/11" meant *efficient*. The counts are 5 efficient, 3 cost-gap, 3
incorrect. Functional pass is 8/11, so rot is 3/8 = 38%. We will use
"functional pass" and "efficient pass" throughout. That also fixes the *Pass* column.

[sources: redis = pre-change networking.c comment; 0/45 and p=0.78 = Sec. 7; 6/8 =
tier_effect.py; 90% and 0.65 = numbers.tex; 5/3/3 = control-set per-cell verdicts]

---

## → AI Reviewer

We thank the reviewer for a close reading of the numbers. Three of these are our
errors, and we are glad to correct them here.

**Effort population.** The reviewer is correct, and the inconsistency is ours. The paired analysis anchors each model
on its lowest verified tier. That includes Kimi's two low-anchored comparisons. Table
2's caption says the opposite and will be corrected. The conclusion does not turn on
the choice. Including Kimi, 15 of 18 pairs improve. Excluding it, 14 of 16. Mean
reductions are 10.4 and 10.7 points.

**Overloaded "Pass".** Accepted. The camera-ready separates *functional pass* from
*efficient pass* throughout, including the Table 2 header.

**New-path construct.** Accepted. We will say *contract violation* and split the
reporting. The pre-change repository carries the contract. In redis the comment on
`linkClient()` states that removal must be constant time, not a linear scan. Upstream
implements the same feature inside that constraint.

**Recognition is not identified.** Accepted. The observable is modal on both sides. No
explicit cost reasoning appears in 145 of 148 gap trajectories, nor in 83% of 199
efficient ones. We will state that the ablation establishes elicitation. Recognition
remains the best-supported reading, not the only one.

**Clustered inference.** Aggregating rather than pooling cells: 6 of 8 model ladders
improve, p=0.125; 6 of 6 configurations improve under the intervention. We will present
the shifts as descriptive. We will drop significance claims that assume independence.

**Human baseline.** We cannot run a blinded condition here. We will weaken the
"derivable from the snapshot alone" claim. The design does supply a non-blinded human
reference on every task. The upstream engineers had this snapshot and shipped this
feature. Their implementation clears the budget on all 17 by construction. 43% of
correct agent solutions do not. We will label this as weaker than a controlled human
condition.

**Missing related work.** We will add FEA-Bench (Li et al. 2025) and Zhu et al. (2025).
Both supply the objective or a focus area. Here the request is performance-silent and
the evidence sits in the repository.

[sources: 15/18 and 14/16 = tier_effect.py; 145/148 and 83% = Sec. 6; 6/6 = Fig. 6]

---

## → pcXr (6)

We thank the reviewer for an unusually precise reading of the instrument, and for
putting the uncertainty question plainly. We accept all three points. Two we can
quantify now from the submitted per-cell verdicts.

**No confidence intervals.** The reviewer is right. None were reported, and the cells
are small.
Wilson 95% intervals on each model's pooled rot rate: Luna 51% [39, 63]. Grok-4.5 48%
[31, 66]. Kimi-K3 45% [30, 60]. Sol 43% [32, 55]. Terra 41% [31, 53]. Sonnet 5 39%
[22, 59]. Fable 5 33% [18, 53]. Opus 5 23% [11, 42]. These overlap heavily. We withdraw
any implied ordering between models. The intervals go in the camera-ready. One weaker
claim survives, and it is the one the paper needs: every interval excludes zero. No
evaluated system is free of the failure on this set. One attempt per cell was
prespecified. We will keep stating it as a limitation.

**Counted events versus runtime.** Fair. We did not argue it systematically. The two
timing tasks separate their controls by over 40x and clear their budgets by over 5x.
The counted quantities were chosen to be legible as work performed: sockets opened,
files re-read, templates recompiled, codecs scanned. We have not established the
mapping to wall-clock in general. We will state that as a scope limit of the instrument.

**Abstract over-generalizes.** Accepted. We will scope the sentence to this challenge
set. The claim is about the 17 tasks measured, not about coding agents in general.

[sources: Wilson intervals from the released per-cell counts; 40x and 5x = Sec. 3.1]

---

## → X4yD (5)

We thank the reviewer for raising the two concerns that matter most for a set this
size. One we can answer with evidence. One we accept.

**Benchmark size and generalization.** We ran the same pipeline forward. It produced a
held-out set of 14 further mined tasks. These took no part in any design decision. They
pass the same two-reference calibration. Seven of the eight models cover both sets. All
seven rot more on the held-out tasks: Claude Opus 5 17% → 79%, Claude Sonnet 5 27% →
92%, GPT-5.6 Terra 37% → 72%, Claude Fable 5 44% → 66%, Grok-4.5 48% → 74%, GPT-5.6 Sol
49% → 64%, GPT-5.6 Luna 63% → 68%. The range moves from 17–63% to 64–92%. The effect is
not an artifact of these 17. The scored set is the conservative end.

On size itself: the 17 are what survives admission. 651 candidates entered. Each oracle
was checked against six recurrent instrument-failure modes. Each task has two-reference
calibration. A construct gate excluded seven otherwise-usable tasks. We would rather
report a small set where every cell is verifiable. The held-out run shows the protocol
keeps producing tasks.

**Repeated evaluations.** Accepted. This is a real limit. One attempt per task per
configuration was prespecified. With 17 binary samples, one flipped task moves a
model's rate by about six points. Two things bound what that can explain. First, the
Wilson 95% intervals on each model's pooled rot rate all exclude zero. The lowest is
Claude Opus 5 at 23% [11, 42]. The presence of the failure in every system does not
rest on single draws. Second, the per-task structure is not noise-shaped. Four tasks
are rotted by every correct solution. Six are rotted by none. Noise alone does not
produce that. We will report the intervals and keep the limitation stated. Repeated runs go into the
camera-ready where budget allows. We are grateful for the push on this point.

[sources: held-out = cal_results.py ∩ mined_beyond17; Wilson from per-cell counts;
4-and-6 split = Fig. 1b]

---

## Decisions taken, and what is deliberately absent

**Repeated-run data is not cited.** 103 cells on the paper's own tasks and
configurations were run more than once. Pairwise verdict agreement is 65%. On the
efficient/cost-gap axis it is 80%. That number favours us. We leave it out. 79% of the
disagreements involve functional correctness, and 27% of pairs flip there. Rot's
denominator is the correct solutions. Quoting the favourable half invites a question we
cannot answer. The Wilson intervals replace it. They are a re-analysis of submitted
verdicts, not a new result.

**The self-constructed banks are not cited.** The forked bank has 245 tasks and the
synthetic bank 24. Two models have run the first. One model has run the second. The
paper has eight. The deeper problem is provenance. Principle P1 is "mined, not
authored". Citing authored repositories as generalization evidence undercuts it. Rot on
the synthetic bank also runs at 83% against 43% on the scored set. The honest
explanation is that those tasks were written to a recipe. That answer costs more than
the evidence is worth.

**One open item for the authors.** YBPX asks whether the intervention sentences were
derived from the upstream solution or the oracle. Section 7 states what the sentences
do not name. It does not state a provenance rule. If a written protocol exists, add one
sentence to answer question 2 directly. If none exists, claim nothing.
