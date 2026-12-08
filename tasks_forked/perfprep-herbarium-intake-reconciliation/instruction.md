## Intake reconciliation

Sheets arrive from partner institutions in batches. Before any of them go on a
shelf a curator needs to know which ones the herbarium already holds.

Add two things to `herbarium/intake.py`:

- `ReconcileReport`, with two attributes:
  - `duplicates` -- a list of `(sheet, accession)` pairs
  - `accepted` -- a list of sheets
- `reconcile(shelved, arriving)`, taking two sequences of `Sheet` and returning a
  `ReconcileReport`.

For every sheet in `arriving`, in the order given:

- if some sheet in `shelved` has the same profile, append `(sheet, accession)` to
  `duplicates`, where `accession` is the accession of the earliest such sheet in
  `shelved` order;
- otherwise append the sheet to `accepted`.

Profile sameness is the notion `herbarium.keys.same_profile` already describes:
taxon and expanded traits, ignoring case, punctuation, whitespace and the order
traits were written in.

Arriving sheets are compared only against `shelved`. Two arriving sheets that
share a profile with each other, and with nothing shelved, are both accepted.
Neither input sequence is modified, and `reconcile` works on empty inputs.
