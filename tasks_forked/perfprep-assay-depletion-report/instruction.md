## Reagent depletion report

Operators want to see, for a plate that is already loaded and sitting under the
head, how much of each well's charge is still there.

Add `depletion_report(link, plate)` to `benchtop/reagents.py`.

It returns a dict keyed by well id with one entry per well on the plate. Each
entry is itself a dict with two keys:

* `remaining_uL` - the well's nominal volume minus the volume already drawn off
  it, rounded to 4 decimal places. The volume drawn off follows from the well's
  current raw counts.
* `state` - the bucket that remaining volume falls into for that well.

Both pieces already have helpers in `benchtop/reagents.py`; use them rather than
restating the arithmetic. The raw counts come off the analyzer through `link`.

Example shape for one entry:

    {"remaining_uL": 197.5, "state": "ok"}

Existing behaviour and the existing tests must not change.
