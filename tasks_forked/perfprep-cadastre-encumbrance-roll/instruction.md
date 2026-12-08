# Encumbrance roll

`cadastre/roll.py` holds the tabular views we build from a survey once the
register has been consulted. Add one more alongside them:

```python
build_encumbrance_roll(registry, survey)
```

It returns a list of dicts, one per survey entry the surveyor left standing
whose folio the register reports with a status other than `vacated`. Each dict
has exactly these keys:

- `"code"` -- the parcel code from the survey entry
- `"holder"` -- the holder the register gives for that parcel
- `"band"` -- the zoning band the register gives for that parcel
- `"encumbered"` -- the sum of `hold.amount` across the entry's holds, and `0`
  when the entry carries no holds

Lines come back ordered by `"encumbered"` descending, with ties broken by
`"code"` ascending. Withdrawn entries never appear in the roll, and neither do
parcels the register reports as vacated. A survey with nothing standing gives
back an empty list.

The existing tests must keep passing.
