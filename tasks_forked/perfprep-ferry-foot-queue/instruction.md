## Walk-on gate

The harbour office now takes the foot-passenger queue as one
`issue_foot_queue(office, walkons)` call. Add the function to
`ferrysheet/office.py`.

`walkons` is an ordered list of `WalkOn` records from
`ferrysheet.passenger`. Each record carries a `passenger`, the
`arrived_at` tick, and a `has_cycle` flag. Issue a boarding chit for
every walk-on the walk-up window would accept, in gate order, and
return that list of `Chit` values.

Treat each walk-on exactly as `walkup_window` / `issue_chit` would
treat the same passenger:

- a blank or missing name raises `Refusal`
- a fare class that is not on the roster raises `Refusal`
- a name already on today's sailing is skipped (no chit in the result)
- `has_cycle` adds the roster cycle supplement to the class fare
- issued names are recorded on the office sailing list

Walk-ons that are skipped do not appear in the returned list. An empty
gate returns an empty list.
