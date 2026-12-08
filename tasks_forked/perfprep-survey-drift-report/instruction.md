## Add a drift report

Surveyors reviewing a new revision want a per-parcel account of what moved,
rather than the tag-level summary `reconcile` gives them.

Add `drift_report(previous, current)` to `cartogram/report.py`.

It takes two `Sheet` objects and returns a `list` of plain `dict`s, one per
parcel of `current` that drifted, walking `current.parcels` in the order the
sheet lists them. Each dict has exactly these keys:

- `"tag"` -- the parcel tag
- `"from_band"` -- the band the previous revision filed the tag under
- `"to_band"` -- the band the current revision files it under
- `"weight_delta"` -- the current weight minus the previous weight, an `int`

Rules:

- A tag the previous revision does not record is not drift; leave it out.
- A tag whose band and weight both match the previous revision is not drift
  either; leave it out.
- A tag the previous revision records but the current one does not is not in
  the report at all -- this report is about parcels that survived.
- Sheets may name the same tag twice, a correction filed later in the same
  revision. Resolve a tag against the previous revision the way the rest of the
  package does, so the later entry is the one the report compares against.
- The report holds nothing back beyond those rules: a band change alone, a
  weight change alone, or both, all produce an entry.

Example, with `previous` recording `PL-1 arable 40` and `PL-2 timber 12`, and
`current` recording `PL-2 timber 20`, `PL-1 fallow 40` and `PL-9 pasture 5`:

    [{"tag": "PL-2", "from_band": "timber", "to_band": "timber", "weight_delta": 8},
     {"tag": "PL-1", "from_band": "arable", "to_band": "fallow", "weight_delta": 0}]

Keep the existing tests passing.
