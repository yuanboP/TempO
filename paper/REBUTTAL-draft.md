# AAAI-27 #46290 rebuttal draft

Constraints: 2500 characters max, plain text, NO URLs, no new results, no file
uploads. Every number below is already in the submitted PDF or recomputed from the
submitted per-cell verdicts; nothing here is a new experiment.

---

## DRAFT (paste-ready)

**Contract on new paths (YBPX, AI).** "Regression" was the wrong word; we will say
*contract violation* and report new-path and old-path tasks separately. The claim is
not that the path was cheaper before, but that the repository fixes how this class of
work is done and the engineers who shipped this feature paid the lower cost. Crystal
(Fig. 2b): the pre-change code already walks every codec; upstream builds the map
inside that walk, adding no traversal, while 19 of 21 correct solutions re-scan all
codecs per lookup, a median 55x the budget. The upstream fix proves the
feature does not require the added work. Admission required naive >= 2x pre-change or a
new path (7 excluded). Camera-ready adds a per-task table of the evidence form and its
location.

**Intervention sentences (AjSf, YBPX, AI).** Each names the invariant the upstream fix
preserves and names no mechanism, metric, file or API (Sec. 7); the agent must still
locate the code and choose an implementation. Three results argue they are not recipes:
no already-efficient run became a cost gap (0/45); rot falls to 8%, not 0; and the
correctness cost is equal on both sides of the split (Fisher p=0.78). We agree the
ablation shows elicitation, not recognition alone, and will state that weaker claim.

**Dependence (YBPX Q3, pcXr, X4yD).** Aggregating the submitted verdicts rather than pooling
cells: the effort effect holds for 6 of 8 ladders (p=0.125, Sec. 5) and the intervention
improves 6 of 6 configurations (Fig. 6). Direction is unchanged; we claim no
ladder-level significance. The effort population is each model's lowest verified tier:
15/18 pairs with Kimi, 14/16 without (mean 10.4 and 10.7 points); Table 2's caption
contradicts this and will be corrected.

**Counts (YBPX Q5).** "Passes 5/11" meant efficient. The 11-task post-cutoff audit is 5
efficient, 3 cost-gap, 3 incorrect: functional pass 8/11, rot 3/8 = 38%. We will use
"functional pass" and "efficient pass" throughout.

**Gate 2 (YBPX Q4).** 100% is the gate-1 split; on 129 blind recodes the four-way code
agrees 90%, kappa 0.65.

**Why not infer the budget from the snapshot (AjSf)?** That is the finding. The
evidence is derivable: agents reach the relevant mechanism in 147 of 148 cost-gap runs,
yet only 2 connect it to cost. The limit is not access to the pre-change behaviour but
treating it as a constraint; recovering it automatically is the study this motivates. 17 tasks remain a challenge set: we claim existence, not prevalence.


---

## Notes for the author (not part of the rebuttal)

- Character count must be checked in the OpenReview form before pasting.
- VERIFY BEFORE SENDING: the claim that intervention sentences were written from the
  invariant and "not from its diff or the oracle" must match whatever protocol was
  actually followed and recorded in the supplement. The submitted paper states the
  sentence "names no mechanism, no metric, no file, and no API" but does not state the
  provenance rule; if no written protocol exists, drop the clause "not from its diff or
  the oracle" rather than assert it.
- The second worked example YBPX asked for did not fit in 2500 characters. Crystal is
  the one already in the paper, so it costs the reviewer no new context.
- Not usable under AAAI rules: the harness-side intervention (87% -> 43% with no cost
  wording), the held-out 17-task generalization check, and repeated sampling. These are
  camera-ready or follow-up material. Do not allude to them.
- `jobs/luna-max-ctrl26` is empty: the 5/3/3 split is taken from numbers.tex and
  table_merged_standard.json, not from the original trials. If the SPC asks for the
  raw records, they must come from the submitted Code/Data supplement.
