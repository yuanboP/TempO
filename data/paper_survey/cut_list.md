# Cut list — `paper/aaai-v3-7page/main.tex`

Target: ≥400 body words. **Identified: ~1,010 words** (855 from Part 1/2, ~155
additional from Part 3 merges that do not overlap Part 1/2).

Editorial principle applied, per author instruction: the paper reports **what is
true about agents**, not **what happened to the authors while measuring it**. A
methodological safeguard earns its words only if a reviewer would otherwise
doubt a number. "We found our instrument was broken and fixed it" is worth one
clause, once, in the section that owns the instrument — never a second time.

Measured section sizes (words, incl. captions; total 8,293):

| section | lines | words |
|---|---|---|
| abstract | 63–101 | 320 |
| fig1 caption | 103–120 | 133 |
| intro | 123–213 | 720 |
| P1–P4 | 219–285 | 552 |
| tab:stats | 287–310 | 92 |
| anatomy | 312–351 | 243 |
| mining | 353–371 | 141 |
| **eval-eval** | 373–443 | **699** |
| setup | 445–521 | 636 |
| **tab:main caption** | 527–587 | **495** |
| results | 591–669 | 773 |
| mechanism intro | 672–701 | 218 |
| tab:ftax | 703–726 | 110 |
| fig awareness | 728–744 | 121 |
| protocol+findings | 746–820 | 674 |
| ablations | 822–942 | 973 |
| related | 944–1036 | 663 |
| discussion | 1038–1102 | 582 |
| conclusion | 1104–1121 | 148 |

The two fattest non-result regions are §3.4 *Evaluating the Evaluation* (699 w)
and the Table 2 caption (495 w). Together they are 14% of the paper and contain
almost no findings.

---

## PART 1 — Classification table

Verdict key: **CUT** = delete entirely; **COMPRESS** = keep the claim, kill the
narration; **KEEP** = reviewer needs it, but see Part 2 for a shorter form.

| # | Line(s) | Quote (abbrev.) | Verdict | Why / save |
|---|---|---|---|---|
| A | 254–256 | "No number in this paper is produced by an LLM judge; every verdict is a deterministic measurement, and Section~\ref{sec:eval-eval} audits these instruments rather than asserting their validity." | COMPRESS | Claim already in abstract L76–77; the "audits rather than asserts" half is self-congratulation. −20 |
| B | 261–263 | "The regressed/correctness split is the load-bearing distinction: rot is only meaningful \emph{conditioned on functional correctness}." | CUT | Stated formally in Task Anatomy L321–323 ("$\textsc{Reg}$ is defined exclusively on functionally correct workspaces"). −16 |
| C | 263–264 | "The instruments are built to err in one direction." | CUT | Pure topic sentence for the sentence that follows it. −9 |
| D1 | 268–274 | "The oracles also admit solutions that do not look like the reference, which is the check that matters for over-pinning…" | COMPRESS | KEEP the 81-trial / 60% / median-0.25 numbers (they answer the over-pinning reviewer); cut the framing and the trailing "where an audit found an oracle pinning an incidental API choice, the task was rewritten or withdrawn." −34 |
| D2 | 441–443 | "\textbf{Ground-truth audit:} an independent audit verified each careful reference against the upstream fix and rewrote oracles that pinned incidental API choices." | CUT | Verbatim duplicate of D1's trailing clause. −23 |
| E | 375–382 | "Auto-built oracles pass their own reference calibration yet fail in the field… six-disease taxonomy… The audit is adversarial and it finds things." | COMPRESS | KEEP the six-disease taxonomy — it is the genuine methodological contribution reviewers reward. CUT the gloss in each disease name and the rhetorical last sentence. −17 |
| F | 382–387 | "Reviewing the \NtasksControl{}-task control set alone returned defects on 8 of 11 tasks: four oracles that labelled a crash…, one that keyed on a literal prompt string…, one gate stricter than its own instruction, and one over-pinned reference…" | COMPRESS | The count 8/11 is evidence the audit bites; the four-item bill of particulars is supplement material. −34 |
| G | 387–393 | "Repairing the diseases re-adjudicated 456 historical verdicts and raised one model-tier's measured pass rate from 7\% to 53\%…" + epoch discipline | KEEP (shorter) | 7%→53% is the single most persuasive instrument-validity number in the paper; a reviewer needs it. Merge the two epoch-discipline sentences into one. −12 |
| H | 395–409 | "\textbf{Discriminativeness:} … The gate is applied at admission; the oracle repair later moved three headline tasks across it, and we keep them rather than re-filter after seeing the scores. Thirteen tasks is small by construction…" | COMPRESS | KEEP the filter definition and the "rot rates are conditional, not base rates" bound — that is a real validity limit. The three-tasks-crossed-the-gate anecdote and the quantity-vs-quality apologia are process. Also duplicates Limitations L1052–1056. −30 |
| I | 414, 419–423 | "Splitting rot by that grading is informative." … "That last figure is the thinnest number doing the most anti-contamination work and we flag it as such…" | COMPRESS | KEEP that the 38% is thin (honest, and a reviewer will check). CUT the meta-commentary about which of our own numbers we like least. −35 |
| J | 423–429 | "A verbatim-overlap audit of passing solutions over-reports memorization on its own: 11 of 81…" | COMPRESS | Keep the finding (overlap over-reports); cut the hedging apparatus. −17 |
| K | 429–441 | "Decisively, a \NtasksControl{}-task \emph{post-cutoff control set}… Decisive for the central quantity… Note the direction of any residual contamination bias…" | COMPRESS | KEEP entirely as a result (this is the contamination defence). But "Decisively"/"Decisive for" fire twice in five lines, and the bias-direction sentence repeats L415–417 verbatim in content. −37 |
| L | 456–460 | "we log measured output tokens per trial, read back from each trial's own record rather than from the request (…derivation released)" | COMPRESS | Keep the medians. "Read back from the record rather than the request" is stated three times in the paper (here, L474–476, L573–577). −22 |
| M | 461–465 | "these are excluded as \textsc{verifier-error} rather than counted as failures, since attributing an infrastructure fault to the model would inflate exactly the quantity we measure." | KEEP (shorter) | Reviewer will ask what happened to the 50 lost attempts. −8 |
| N | 472–478 | "for one model the setting does not reach the model in our configuration, which we detected by reading measured tokens back from the trial artifacts rather than trusting the request" | COMPRESS | Same fact appears at 45 words inside the Table 2 footnote (item Q). Keep it once, here, short. −26 |
| O | 486–498 | "\paragraph{Which trials are in which pool.} Three pools appear here and they are not nested, so we name them…" | KEEP (shorter) | Genuinely needed: 268 vs 358 vs ablation arms will otherwise read as an inconsistency. But the justification clauses ("because a per-task rate should not be decided by a best-of-two rule") and the trailing epoch sentence go. −35 |
| P | 562–568 | "A ``--'' means the tier was not part of this scoring sweep… two further cells exist in our job archive… We report the sweep as it was defined rather than adding cells after seeing their scores." | COMPRESS | KEEP the 41%→37% number (a reviewer who spots the missing cells needs it). CUT the pre-registration virtue signal. −52 |
| Q | 568–577 | "$^{\ddagger}$Grok-4.5's trials predate the oracle audit… Its numbers appear because omitting a model we ran would be worse, not because they are comparable. Grok-4.5's effort setting also does not reach the model…" | COMPRESS | 110-word footnote for a row that is already below the rule and excluded from every quoted range. Keep two facts: pre-audit epoch, effort inert. −55 |
| R | 676–684 | "The coding frame is fixed in advance and, like every other number here… Fourteen trajectories from the original coding are excluded… Excluding rather than explaining them is the discipline the audit exists to enforce." | COMPRESS | KEEP the exclusion counts (18 coded, 14 dropped) — otherwise the N looks cherry-picked. CUT the moralising last sentence. −41 |
| S1 | 188–189 | "The taxonomy separates agent-level retrieval failures from model-level decision preferences, and each class implies a different remedy." | CUT | Verbatim-equivalent to L746–748 ("F1 indicts the agent loop's exploration; F2--F4 indict the model's decision preferences"). −20 |
| S2 | 772–774 | "The finer split between ``never connected'' and ``considered and rejected'' is where the remaining disagreements fall, and we make no quantitative claim about it." | CUT | Said again 8 lines later at L781–785 with more detail. −24 |
| T | 912–919 | "An earlier version of this experiment under the pre-repair oracles showed a dramatic gap between the cost-envelope and all other rungs; most of that gap was grader artifact, which is why every intervention number here is re-adjudicated." | CUT | The archetype of the banned genre: a result we no longer believe, narrated so the reader can watch us stop believing it. The re-adjudication fact is already in the table caption and §3.4. −40 |
| U | 846–852 | "all arms and both baseline waves are adjudicated under the repaired oracles on the full \Ntasks{}-task headline set" | COMPRESS | Third statement of the same fact (also L831–833 caption, L390–393). −12 |
| V | 1072–1074 | "Finally, our own audit changed the oracles mid-project; we repaired, re-adjudicated all 456 historical verdicts, and never mix epochs---an episode we document as a caution for benchmark builders." | CUT | Fully stated in §3.4 and in Table 1. "A caution for benchmark builders" is the paper congratulating itself for a bug. −29 |
| W | 1065–1068 + 584–585 | "Per-tier cells rest on 10--13 trials; we therefore treat per-tier orderings as trends… single-trial orderings earlier in this project produced artifacts that larger samples dissolved." | COMPRESS | Third statement of "per-tier orderings are trends" (also L644–646, L584–585). Keep once, in Results, where the noise floor is derived. −33 |
| X1 | 1076–1080 | "All evaluated models are named, with their effort tiers and evaluation dates; three GPT-5.6 variants were private previews…" | CUT | Duplicates L1069–1070 six lines earlier. −25 |
| X2 | 1086–1090 | "A third party can re-grade our artifacts, run any new model on the benchmark, and recompute the contamination split, the per-task decomposition, the failure taxonomy, and the intervention ladder…" | CUT | Re-lists, as verbs, the noun list immediately above it. −30 |
| X3 | 1090–1102 | "The scoreboard of Table~\ref{tab:main} is the exception… our released rebuild script reproduces 5 of its 19 cells exactly… We release the script and its per-cell diff so the discrepancy is auditable, and we do not claim Table~2 is reproducible from the artifacts." | KEEP (much shorter) | This is a real disclosure and cutting it would be dishonest — a reviewer who reruns the script must find it pre-empted. But it takes 120 words to say what fits in 70. −50 |
| Y | 358–371 | "Every task survives a funnel whose gates are deliberately lossy: quality is bought by attrition. Of nearly 2,000 repositories surveyed…" | COMPRESS | Funnel numbers are already in Table 1. Keep the prose funnel only for the gates Table 1 cannot show. −35 |
| Z | 152–154 | "The engineers' own upstream fix is the existence proof that an efficient solution was reachable---an existence proof, not a measured human baseline: admission \emph{requires} that the upstream fix pass, so its score is fixed by construction…" | COMPRESS | Says "existence proof" twice in one sentence; P1 (L225–230) says the whole thing again. −19 |
| AA | 114–118 | "Each bar pools 13--63 trials across that model's effort tiers, so unlike the per-tier cells of Table~\ref{tab:main} these proportions sit above the run-to-run noise floor…" | COMPRESS | Caption is arguing with Table 2 before the reader has seen Table 2. −15 |

**Part 1/2 subtotal: −855 words.**

### Passages deliberately marked KEEP (do not touch)

- **L249–252** — "all 25 reference-calibration constants the oracles print are identical on every run" (one task 64×). This is a *result about the instrument*, not narration, and it is the answer to "are your oracles flaky?"
- **L256–261** — reward-hacking guard rails (functional gate first, positive self-calibration probes, `VerrErr` not a score). Three clauses, three distinct attacks pre-empted. Already minimal.
- **L264–268** — "our rot rates are therefore lower bounds." One sentence, load-bearing.
- **L387–389** — 7%→53% grader-error swing. The single best argument that the audit was necessary.
- **L480–484** — scaffold confound (8/31 vs 0/15; first place becomes last). This is a *finding about benchmark methodology*, publishable on its own.
- **L629–650** — the noise-floor derivation and the rank-resampling result. This is the paper's strongest methodological contribution and reads as a finding, not as narration.
- **L486–498** — pool definitions (shortened, see O).
- **L750–774** — two-layer coding protocol (shortened, see S2).

---

## PART 2 — Exact replacement text

Replacements are given as `OLD →` / `NEW`. Every number and every finding is
preserved; only the narration around them is removed.

### A — L254–256

OLD: `No number in this paper is produced by an LLM judge; every verdict is a deterministic measurement, and Section~\ref{sec:eval-eval} audits these instruments rather than asserting their validity.`

NEW: `No verdict in this paper is produced by an LLM judge.`

### B — L261–263

OLD: `The regressed/correctness split is the load-bearing distinction: rot is only meaningful \emph{conditioned on functional correctness}.`

NEW: *delete.*

### C — L263–264

OLD: `The instruments are built to err in one direction.`

NEW: *delete.*

### D1 — L268–274

OLD: `The oracles also admit solutions that do not look like the reference, which is the check that matters for over-pinning: across 81 passing headline trials audited for overlap with the upstream fix, 60\% reproduce less than half of it verbatim (median overlap 0.25). Passing is a property of the cost signal, not of resembling the engineers' patch---and where an audit found an oracle pinning an incidental API choice, the task was rewritten or withdrawn.`

NEW: `Oracles are also not over-pinned to the reference: of 81 audited passing headline trials, 60\% reproduce less than half of the upstream fix verbatim (median overlap 0.25). Passing is a property of the cost signal, not of resembling the engineers' patch; oracles that pinned an incidental API choice were rewritten or the task withdrawn.`

### D2 — L441–443

OLD: `\textbf{Ground-truth audit:} an independent audit verified each careful reference against the upstream fix and rewrote oracles that pinned incidental API choices.`

NEW: `\textbf{Ground-truth audit:} every careful reference was independently verified against the upstream fix.`

### E — L375–382

OLD: `Auto-built oracles pass their own reference calibration yet fail in the field, because calibration exercises only the happy path the builder authored. Auditing every oracle against field trials yielded a six-disease taxonomy---verdict conflation (exception paths mislabeled \textsc{regressed}), over-pinning, thin margins, silent abstention, environment fragility, and uncalibrated instruments---now operationalized as repair rules and build-time constraints (supplementary). The audit is adversarial and it finds things.`

NEW: `Auto-built oracles pass their own calibration yet fail in the field, because calibration exercises only the happy path the builder authored. Auditing every oracle against field trials yielded a six-disease taxonomy---verdict conflation, over-pinning, thin margins, silent abstention, environment fragility, uncalibrated instruments---now operationalized as build-time constraints (supplementary).`

### F — L382–387

OLD: `Reviewing the \NtasksControl{}-task control set alone returned defects on 8 of 11 tasks: four oracles that labelled a crash on the measurement path as a regression, one that keyed on a literal prompt string so a legitimate rewording would fail, one gate stricter than its own instruction, and one over-pinned reference---all repaired before any trial was scored.`

NEW: `The audit bites: reviewing the \NtasksControl{}-task control set alone returned defects on 8 of 11 tasks, all repaired before any trial was scored.`

### G — L390–393

OLD: `All numbers in this paper come from the repaired epoch, and verdicts from different oracle versions are never mixed. Every intervention contrast in Section~\ref{sec:ablations} was re-adjudicated under the repaired oracles, so grader repair cannot masquerade as a treatment effect.`

NEW: `All numbers here come from the repaired epoch and epochs are never mixed---including every intervention contrast in Section~\ref{sec:ablations}, so grader repair cannot masquerade as a treatment effect.`

### H — L396–409

OLD: `\textbf{Discriminativeness:} tasks solved efficiently by nearly all models are excluded---if every model passes, the constraint was not hidden---seven built tasks were retired on this ground alone, a rejection reason we distinguish from instrument defects because the two say opposite things about a task. The gate is applied at admission; the oracle repair later moved three headline tasks across it, and we keep them rather than re-filter after seeing the scores. Thirteen tasks is small by construction: we trade quantity for quality, and we spend the resulting budget on depth rather than breadth. No claim in this paper rests on a task-level ranking, and the causal claim (Section~\ref{sec:ablations}) is tested \emph{within task}, pairing each task against itself across conditions. This filter also bounds interpretation: measured rot rates are conditional on tasks that defeat at least one model, and do not estimate base rates in unfiltered feature work.`

NEW: `\textbf{Discriminativeness:} tasks solved efficiently by nearly all models are excluded---if every model passes, the constraint was not hidden---retiring seven built tasks; the gate is applied at admission and never re-applied after scoring. It bounds interpretation: rot rates are conditional on tasks that defeat at least one model and do not estimate base rates in unfiltered feature work. Thirteen tasks is small by construction, so no claim rests on a task-level ranking and the causal claim (Section~\ref{sec:ablations}) is tested \emph{within task}.`

### I — L414 and L419–423

OLD (L414): `Splitting rot by that grading is informative.`

NEW: *delete* (the following sentence carries it).

OLD (L419–423): `That last figure is the thinnest number doing the most anti-contamination work and we flag it as such: two of the five clean tasks are never rotted by anyone and a third contributes two regressions in 29 trials, so the 38\% rests on the remaining two. The post-cutoff control set, not this split, is what carries the contamination argument.`

NEW: `The 38\% is thin---two of the five clean tasks are never rotted and a third contributes two regressions in 29 trials---so the post-cutoff control set, not this split, carries the contamination argument.`

### J — L423–429

OLD: `A verbatim-overlap audit of passing solutions over-reports memorization on its own: 11 of 81 audited passing headline trials reproduce more than 90\% of the upstream fix, ten of them exactly, but they concentrate on two tasks and spot-checks show in-context mirroring of adjacent snapshot code, irreproducible closed-book.`

NEW: `Verbatim overlap over-reports memorization: 11 of 81 audited passing trials reproduce more than 90\% of the upstream fix, but they concentrate on two tasks and reflect in-context mirroring of adjacent snapshot code, irreproducible closed-book.`

### K — L429–441

OLD: `Decisively, a \NtasksControl{}-task \emph{post-cutoff control set}, mined only from commits merged after every evaluated model's knowledge cutoff and built by the same pipeline, bounds recall end-to-end. Two configurations---a top-tier private model and a public one---were run on it, and both pass \CtrlPass{} with solutions architecturally divergent from the upstream references. Decisive for the central quantity, \emph{rot replicates where memorization is impossible}: 38\% and 44\% of their correct control-set solutions regress---straddling the low end of the headline range, but unmistakably the same phenomenon. Note the direction of any residual contamination bias: recalling the upstream \emph{careful} fix can only deflate measured rot, so the headline range is conservative.`

NEW: `What bounds recall end-to-end is the \NtasksControl{}-task \emph{post-cutoff control set}, mined only from commits merged after every evaluated model's knowledge cutoff and built by the same pipeline. Two configurations---a top-tier private model and a public one---both pass \CtrlPass{} with solutions architecturally divergent from the upstream references, and, decisively for the central quantity, \emph{rot replicates where memorization is impossible}: 38\% and 44\% of their correct solutions regress, straddling the low end of the headline range.`

### L — L456–460

OLD: `we log measured output tokens per trial, read back from each trial's own record rather than from the request (medians range from 6.6k at the lowest tier to 27.2k at the highest, non-monotonically; derivation released), and treat effort labels as grouping only.`

NEW: `we log measured output tokens per trial (medians 6.6k--27.2k, non-monotonic in the label) and treat effort labels as grouping only.`

### M — L463–465

OLD: `these are excluded as \textsc{verifier-error} rather than counted as failures, since attributing an infrastructure fault to the model would inflate exactly the quantity we measure.`

NEW: `these are excluded as \textsc{verifier-error}, since charging an infrastructure fault to the model would inflate the quantity we measure.`

### N — L472–478

OLD: `Effort is set through each provider's documented parameter; for one model the setting does not reach the model in our configuration, which we detected by reading measured tokens back from the trial artifacts rather than trusting the request; we pool its tiers rather than report an effort trend. The full per-run configuration ships with the released trials.`

NEW: `Effort is set through each provider's documented parameter; for one model (Grok-4.5) the request carries it but the trial artifacts show no corresponding change, so its tiers are pooled rather than read as a trend. Full per-run configuration ships with the trials.`

### O — L486–498

OLD: `Three pools appear here and they are not nested, so we name them. \emph{Table~\ref{tab:main}} reports one verdict per model--tier--task cell (\Ntrials{} cells above the rule, plus the 36 reported separately); where a cell was run twice the two runs are collapsed by pass@any. \emph{Per-task and contamination figures} (Sections~\ref{sec:quality}, \ref{sec:results}) use every scored headline trial individually---358 of them, including the second runs that Table~\ref{tab:main} collapses---because a per-task rate should not be decided by a best-of-two rule. \emph{The ablation arms} (Section~\ref{sec:ablations}) are reported only against each other and never enter either of the first two pools. Every trial is from the repaired epoch: re-adjudicated where an oracle changed, natively graded where it did not.`

NEW: `The three pools are not nested. \emph{Table~\ref{tab:main}} reports one verdict per model--tier--task cell (\Ntrials{} cells above the rule, plus the 36 reported separately), collapsing re-run cells by pass@any. \emph{Per-task and contamination figures} (Sections~\ref{sec:quality}, \ref{sec:results}) use all 358 scored headline trials individually, including the second runs Table~\ref{tab:main} collapses. \emph{The ablation arms} (Section~\ref{sec:ablations}) are reported only against each other.`

### P — L562–568 (Table 2 caption)

OLD: `A ``--'' means the tier was not part of this scoring sweep, not that it is unavailable on the model: two further cells exist in our job archive---Claude Fable 5 at xHigh (P9/R4/C0, WSS 0.85) and GPT-5.6 Sol at High---and both are already inside the 358-trial pool that Sections~\ref{sec:quality} and \ref{sec:results} are computed from, so this table and those sections do not range over identical trials. Adding them here would lower this table's rot floor from 41\% to 37\%. We report the sweep as it was defined rather than adding cells after seeing their scores.`

NEW: ```--'' means the tier was outside this sweep, not unavailable: two further cells (Fable 5 xHigh, WSS 0.85; Sol High) sit in the 358-trial pool of Sections~\ref{sec:quality} and \ref{sec:results} but not in this table, and would lower its rot floor from 41\% to 37\%.`

### Q — L568–577 (Table 2 caption, Grok footnote)

OLD: `$^{\ddagger}$Grok-4.5's trials predate the oracle audit and could not be re-adjudicated---3\% of its headline trials fall in the repaired epoch, against 85--91\% for every other model---so it sits below the rule and is excluded from \Ntrials{} and from every range quoted in this paper. Its numbers appear because omitting a model we ran would be worse, not because they are comparable. Grok-4.5's effort setting also does not reach the model in our configuration---the request carries it, the trial artifacts show no corresponding change---so its tiers are pooled into a single point rather than reported as an effort trend.`

NEW: `$^{\ddagger}$Grok-4.5's trials predate the oracle audit (3\% in the repaired epoch, against 85--91\% for every other model) and its effort setting does not reach the model, so it sits below the rule, its tiers are pooled, and it is excluded from \Ntrials{} and from every quoted range.`

### R — L676–684

OLD: `The coding frame is fixed in advance and, like every other number here, is drawn from the repaired-oracle epoch: one base model at three effort tiers across the \Ntasks{} headline tasks, of which the 18 trajectories with failing verdicts \emph{under the repaired oracles} are coded. Fourteen trajectories from the original coding are excluded: eight that the pre-repair oracles had marked as failures and that pass once the instruments are fixed, and six on the two tasks frozen for instrument remediation. Excluding rather than explaining them is the discipline the audit exists to enforce.`

NEW: `The frame is fixed in advance: one base model at three effort tiers over the \Ntasks{} headline tasks, of which the 18 trajectories failing \emph{under the repaired oracles} are coded. Fourteen trajectories from the original coding drop out---eight that pass once the instruments are fixed, six on the two frozen tasks.`

### S1 — L188–189

OLD: `The taxonomy separates agent-level retrieval failures from model-level decision preferences, and each class implies a different remedy.`

NEW: *delete* (kept at L746–748).

### S2 — L772–774

OLD: `The finer split between ``never connected'' and ``considered and rejected'' is where the remaining disagreements fall, and we make no quantitative claim about it.`

NEW: *delete* (kept at L781–785).

### T — L912–919

OLD: `An earlier version of this experiment under the pre-repair oracles showed a dramatic gap between the cost-envelope and all other rungs; most of that gap was grader artifact, which is why every intervention number here is re-adjudicated (Section~\ref{sec:eval-eval}).`

NEW: *delete.*

### U — L846–852

OLD: `We append one of four task-agnostic suffixes to the otherwise identical instructions and re-run one mid-effort model-tier, two independent waves per rung; all arms and both baseline waves are adjudicated under the repaired oracles on the full \Ntasks{}-task headline set.`

NEW: `We append one of four task-agnostic suffixes to otherwise identical instructions and re-run one mid-effort model-tier over the full \Ntasks{}-task set, two independent waves per rung.`

### V — L1072–1074

OLD: `Finally, our own audit changed the oracles mid-project; we repaired, re-adjudicated all 456 historical verdicts, and never mix epochs---an episode we document as a caution for benchmark builders.`

NEW: *delete.*

### W — L1065–1068 and L584–585

OLD (L1065–1068): `Per-tier cells rest on 10--13 trials; we therefore treat per-tier orderings as trends rather than separated estimates and avoid claims that rest on a single cell---single-trial orderings earlier in this project produced artifacts that larger samples dissolved.`

NEW: `Per-tier cells rest on 10--13 trials, so per-tier orderings are trends, not separated estimates.`

OLD (L584–585): `Per-tier orderings are trends, not separated estimates (Section~\ref{sec:results}).`

NEW: *delete* (now stated in Results and Limitations only).

### X1 — L1077–1080

OLD: `All evaluated models are named, with their effort tiers and evaluation dates; three GPT-5.6 variants were private previews at the time of evaluation, so those exact endpoints may not be reachable by a third party.`

NEW: `All evaluated models are named with their effort tiers and evaluation dates.`

### X2 — L1086–1090

OLD: `A third party can re-grade our artifacts, run any new model on the benchmark, and recompute the contamination split, the per-task decomposition, the failure taxonomy, and the intervention ladder with its significance tests exactly from the released verdicts.`

NEW: *delete.*

### X3 — L1090–1099

OLD: `The scoreboard of Table~\ref{tab:main} is the exception: it was assembled over the course of the study, our released rebuild script reproduces 5 of its 19 cells exactly, the rest to within three verdicts, and the trials behind the separately-reported row cannot be attributed to a job at all. Rebuilt end-to-end from the artifacts the headline ranges shift: rot 36--63\% rather than \RotLo{}--\RotHi{}, and 0.67--0.92 falling to 0.29--0.59 rather than 0.69--0.90 falling to 0.27--0.50. The phenomenon and its size are unchanged; the exact endpoints are not independently verifiable. We release the script and its per-cell diff so the discrepancy is auditable, and we do not claim Table~\ref{tab:main} is reproducible from the artifacts.`

NEW: `Table~\ref{tab:main} is the exception: our released rebuild script reproduces 5 of its 19 cells exactly and the rest to within three verdicts. Rebuilt end-to-end, the headline ranges shift---rot 36--63\% rather than \RotLo{}--\RotHi{}, and 0.67--0.92 falling to 0.29--0.59 rather than 0.69--0.90 falling to 0.27--0.50---so the phenomenon and its size hold but the exact endpoints are not independently verifiable. We release the script and its per-cell diff.`

### Y — L358–371

OLD: `Every task survives a funnel whose gates are deliberately lossy: quality is bought by attrition. Of nearly 2{,}000 repositories surveyed across eight ecosystems, roughly 200 showed a qualifying episode---a merged change bundling a user-visible feature with a collateral cost structure. Over 250 episodes were individually specified (hidden mechanism, why a naive implementation regresses, oracle design), about a third of which reached containerized builds with two-sided calibration. Independent adversarial audit and repair, and a final end-to-end smoke test in the production harness (where the careful reference must pass), admitted 41 tasks in total: a 15-task first wave (from which the \Ntasks{}-task headline set is drawn, two tasks being frozen for instrument remediation), a \NtasksNew{}-task second wave, and the \NtasksControl{}-task post-cutoff control set---roughly 2\% of surveyed repositories yield an admitted task, under 1\% a scored headline task.`

NEW: `The funnel is deliberately lossy. Of nearly 2{,}000 repositories surveyed across eight ecosystems, roughly 200 showed a qualifying episode---a merged change bundling a user-visible feature with a collateral cost structure; over 250 episodes were individually specified (hidden mechanism, why a naive implementation regresses, oracle design), about a third of which reached containerized builds with two-sided calibration. Adversarial audit and an end-to-end smoke test in the production harness admitted 41: a 15-task first wave (the \Ntasks{}-task headline set plus two frozen), a \NtasksNew{}-task second wave, and the \NtasksControl{}-task control set---under 1\% of surveyed repositories yield a scored headline task.`

### Z — L152–154

OLD: `The engineers' own upstream fix is the existence proof that an efficient solution was reachable---an existence proof, not a measured human baseline: admission \emph{requires} that the upstream fix pass, so its score is fixed by construction and is not comparable to a model's.`

NEW: `The engineers' upstream fix proves an efficient solution was reachable; because admission requires it to pass, it is an existence proof, not a human baseline.`

### AA — L114–118 (Figure 1 caption)

OLD: `Each bar pools 13--63 trials across that model's effort tiers, so unlike the per-tier cells of Table~\ref{tab:main} these proportions sit above the run-to-run noise floor (Section~\ref{sec:results}); the ordering of the bars is not a ranking, since the models do not share a scaffold.`

NEW: `Each bar pools 13--63 trials over that model's effort tiers, above the run-to-run noise floor (Section~\ref{sec:results}); bar order is not a ranking---the models do not share a scaffold.`

---

## PART 3 — Fifteen worst two-sentences-for-one

Non-overlapping with Part 1/2 unless noted. Running total: **−155 words.**

**1. L156–160 (intro).**
OLD: `The headline phenomenon is stark, and Figure~\ref{fig:divergence} is the whole paper in one image. Score these agents the way current benchmarks do---any functionally correct solution counts---and they succeed on 0.69--0.90 of trials.`
NEW: `Score these agents the way current benchmarks do---any functionally correct solution counts---and they succeed on 0.69--0.90 of trials (Figure~\ref{fig:divergence}).` **−13**

**2. L170–176 (intro).**
OLD: `This is what separates the benchmark from the SWE-bench and SWE-Perf families rather than adding to them: those score whether a \emph{stated} goal was met, whereas every task here withholds the property being graded. A benchmark for that construct cannot be obtained by reprompting an existing task set---the constraint has to be absent from the prompt and present in the repository, which is a property of how the task was mined.`
NEW: `This separates the benchmark from the SWE-bench and SWE-Perf families rather than adding to them: they score whether a \emph{stated} goal was met, whereas every task here withholds the graded property---which cannot be obtained by reprompting an existing task set, since the constraint must be absent from the prompt and present in the repository.` **−17**

**3. L245–248 (P3).**
OLD: `Oracles count \emph{discrete cost events} wherever possible---iteratee invocations, materialization calls, network requests, registered-vs-copied datasets---and fall back to wall time only with a $\geq 5\times$ separation between the two references and the threshold. No task in the headline set required that fallback: every graded signal is a count (P4).`
NEW: `Oracles count \emph{discrete cost events}---iteratee invocations, materialization calls, network requests, registered-vs-copied datasets---with a wall-time fallback (gated at $\geq 5\times$ separation) that no headline task required: every graded signal is a count.` **−16**

**4. L518–521 (Metrics).**
OLD: `A pass@1 leaderboard would report a gap that the efficiency-aware view says is not there. That is the measurement gap this benchmark exists to close.`
NEW: `A pass@1 leaderboard would report a gap the efficiency-aware view says is not there---the measurement gap this benchmark exists to close.` **−7**

**5. L600–604 (RQ1).**
OLD: `One cell is a genuine exception and worth naming: a single high-effort configuration drives its rot down to 14\% of failures---by failing functionally on nearly half the tasks instead. Trading a silent regression for a visible breakage is not the fix we are looking for, but it does show the two failure classes are exchangeable.`
NEW: `One cell is the exception: a high-effort configuration drives rot to 14\% of failures by failing functionally on nearly half the tasks instead---not the fix we want, but evidence the two failure classes are exchangeable.` **−20**

**6. L617–624 (per-task decomposition).**
OLD: `Decomposing by task rather than by model shows the phenomenon is not diffuse. All thirteen tasks have correct solutions: three are never rotted…`
NEW: `Decomposed by task, the phenomenon is not diffuse: all thirteen tasks have correct solutions, three are never rotted…` **−9**

**7. L636–640 (RQ3).**
OLD: `We decline to call that an effect, and the reason is in our own data. Section~\ref{sec:ablations} contains five pairs of runs in which nothing was changed between the two waves; across those pairs the pass count moves by $0$--$3$ tasks…`
NEW: `We decline to call that an effect: across five pairs of runs in Section~\ref{sec:ablations} where nothing changed between waves, the pass count moves by $0$--$3$ tasks…` **−12**

**8. L640–646 (RQ3).**
OLD: `Three tasks is therefore our measured run-to-run noise floor, and it is exactly the size of the largest tier effect in Table~\ref{tab:main}. Every per-tier ordering there should be read as undetermined, and we report them only because suppressing them would hide the instability rather than fix it.`
NEW: `Three tasks is therefore our measured noise floor---exactly the size of the largest tier effect in Table~\ref{tab:main}---so every per-tier ordering there is undetermined, and we report them only because suppressing them would hide the instability.` **−9**

**9. L655–663 (RQ3, budget story).**
OLD: `At the lowest tier the budget (median 6.6k output tokens) is consumed by the \emph{explicit} functional constraints---argument semantics, edge cases, orderings---and the trajectory ends before the implicit axis is ever considered: reasoning does not fail on the constraint, it never reaches it.`
NEW: `At the lowest tier the budget (median 6.6k tokens) is consumed by the \emph{explicit} constraints---argument semantics, edge cases, orderings---so reasoning does not fail on the implicit constraint, it never reaches it.` **−11**

**10. L776–781 (Findings).**
OLD: `Over the 18 coded failing trajectories, retrieval misses are the minority (F1 $=4$, and the blind second coding agrees on 4). Both codings put the same 78\% beyond F1: the mechanism was already in the agent's context and went unused---a decision-level failure, not a retrieval or tooling one.`
NEW: `Over the 18 coded failing trajectories, retrieval misses are the minority (F1 $=4$ under both codings) and both put the same 78\% beyond F1: the mechanism was already in context and went unused---a decision-level failure, not a retrieval one.` **−14**

**11. L867–871 (ablations).**
OLD: `It names no task, no mechanism, and no metric. It reaches \textbf{10/13 and 9/13}---\HThreePass{} mean, the top arm in wave 1 and tied in wave 2. It moves 8 tasks against a measured noise floor of 3 (Section~\ref{sec:results}), where the largest reasoning-effort difference we observe moves 3.`
NEW: `Naming no task, mechanism, or metric, it reaches \textbf{10/13 and 9/13} (\HThreePass{} mean; top arm in wave 1, tied in wave 2), moving 8 tasks against a measured noise floor of 3---the size of the largest reasoning-effort difference we observe.` **−16**

**12. L871–875 (ablations).**
OLD: `Because arms are paired by task within a single model--tier, the comparison admits a paired test. To avoid anchoring on either wave, we score each task by how many of its two waves passed (0, 1, or 2) and test that: …`
NEW: `Arms are paired by task within one model--tier, so we score each task by how many of its two waves passed (0, 1, or 2) and test that: …` **−15**

**13. L878–880 (ablations).**
OLD: `The composition of the gain is the point. Six tasks flip from failure to \textsc{Pass(efficient)} and none regresses in the other direction;`
NEW: `The composition of the gain is the point: six tasks flip to \textsc{Pass(efficient)} and none flips back;` **−9**

**14. L900–904 (ablations).**
OLD: `Two readings follow. First, the constraint is \emph{ignitable by almost any explicit mention}---consistent with the mechanism finding that the failure is discounting, not ignorance. Second, the procedural rung is the only one that also changes the \emph{shape} of trajectories:`
NEW: `The constraint is thus \emph{ignitable by almost any explicit mention}---consistent with a failure of discounting, not ignorance---but the procedural rung alone changes the \emph{shape} of trajectories:` **−17** (overlaps none of Part 1/2)

**15. L1042–1047 (practice).**
OLD: `Review processes that gate agent output on tests and static quality do not catch this class: every regressed solution here passed its functional suite. Cost regressions need a cost gate, and the cheapest mitigation we found is sixty procedural words rather than a larger thinking budget.`
NEW: `Every regressed solution here passed its functional suite, so review that gates on tests and static quality misses this class; cost regressions need a cost gate, and the cheapest one we found is sixty procedural words, not a larger thinking budget.` **−5**

*(Also flagged, if more is needed: L802–810, the two "further regularities" paragraph, can lose ~18 words by folding the instrument caveat into a parenthesis; L964–971 in Related Work can lose ~20 by merging the audit sentence into the sentence before it.)*

---

## Totals

| block | words saved |
|---|---|
| Part 1/2 (process narration) | **855** |
| Part 3 (two-into-one merges, non-overlapping) | **155** |
| **Total** | **≈1,010** |

Against a ~6,470-word body needing to lose 400, this is 2.5× the requirement.
A **conservative tier** — items A, B, C, D2, F, P, Q, R, S1, S2, T, V, X1, X2,
plus Part 3 items 1–15 — is **~470 words** and consists entirely of duplicated
statements, deleted-result narration, and table-caption apologia, with zero
finding-bearing text touched.
