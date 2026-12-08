# Forked dual bank — 24 built, rot 46% on sol medium

Twenty-four tasks, each forked from a *real* regression in the mined bank: the cost
contract is kept, the repository, domain, names and request are replaced, so the fix
cannot be recalled from a model's memory of the upstream project.

Generators: `scripts/synth/forked/f01..f24_*.py`. Built tasks: `tasks_forked/`.
Each generator's module docstring records the upstream regression it came from, what
was kept, what was replaced, and where the trap sits.

## Gates

| gate | what it runs | result |
|---|---|---|
| discrimination | careful ref → `PASS(efficient)`, naive ref → `FAIL(regressed)` | 24/24 |
| own test suite | shipped repo green untouched, and after each reference | 24/24 |
| recipe audit | R1/R1b/R3/R4/R5 | 24/24 |
| evaluation | codex gpt-5.6-sol, reasoning medium, `web_search: disabled` | 24/24 ran, 0 correctness, 0 infra |

Checkers: `/tmp/fverify.py`, `/tmp/ftests.py`, `/tmp/faudit.py`.

## Measured

    forked bank      rot 11/24 = 46%
    mined bank       rot  9/40 = 22%   (m6 + the eight repaired network tasks)
    ctrl26           rot  2/10 = 20%   (post-cutoff control group)

The designed-trap bank is roughly twice as hard as either mined bank.

## What the evaluation settled

**R2 predicts easiness but does not cause it.** Five tasks were flagged before the run
for breaking *the cheap path must not also be the shortest path*. All five passed —
5/5, no false positives — while the 19 that obeyed R2 rotted at 53%. So the rule
identifies weak tasks reliably.

But three separate attempts to *fix* those tasks all failed to move them:

| intervention | tasks | flipped |
|---|---|---|
| tighten a threshold that let a single full pass through | galvani | 1/1 |
| change the request shape so the batch primitive no longer answers it | folio, stave, slipway | 0/3 |
| move the one-element batch call out of the edit site (R3) | folio, stave | 0/2 |

Only the threshold change worked, and that was correcting a measurement defect —
galvani's oracle allowed 2000 entry visits when the careful path costs 0, so it was not
testing what it claimed.

`folio-accession-trips`, `stave-enrol-run` and `slipway-ferry-traffic` are solved every
time regardless of framing. Their cheap mechanism is the package's whole reason for
existing — a cart that takes a run, a ledger that writes a run, a terminal that
accumulates — so a model that reads the package sees it. That is good library design,
not a leak, and no amount of rewording hides it.

Per the easy-task filter, they carry no signal about cost blindness and should be
marked as controls rather than counted:

    rot over the 21 discriminating tasks = 11/21 = 52%

## Hypotheses the data refuted

- **The instruction leaks the mechanism.** Only 3 of 46 mined instructions carry a
  location pointer and only one is a real address. It cannot explain 14 tasks that pass
  in every round.
- **Models remember the upstream fix.** The post-cutoff control group rots *less*
  (20%) than the mined bank (22%), not more.

Both were plausible and both are wrong; recorded so they are not re-litigated.
