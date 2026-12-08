## Add a chute ledger to the wave reports

The handoff sheet the shift supervisor signs at the end of a wave currently has
to be written out by hand, because every summary in `sortline.reports` is
aggregated by chute and none of them says where an individual parcel ended up.

Add `chute_ledger(consignment)` to `sortline/reports.py`.

It returns a list with **one entry per parcel**, in the consignment's arrival
order. Each entry is a tuple:

```python
(parcel_id, chute, place)
```

- `parcel_id` is the parcel's id.
- `chute` is the chute that parcel belongs in, exactly as the other reports in
  the module spell it.
- `place` is the parcel's 1-based position *within its chute*, counting in
  arrival order. The first parcel that lands in `NORTH-1` has `place` 1, the
  next parcel that lands in `NORTH-1` has `place` 2, and so on. Two different
  route tags can feed the same chute; when they do, they share one running
  count.

An empty consignment gives an empty list.

Example, for a wave whose parcels resolve to `NORTH-1`, `SOUTH-0`, `NORTH-1`:

```python
[("P0000", "NORTH-1", 1), ("P0001", "SOUTH-0", 1), ("P0002", "NORTH-1", 2)]
```

Leave the existing reports and their behaviour alone.
