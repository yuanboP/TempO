## Yard sweep lodging

At the end of a round the keeper walks the whole yard, slot by slot, and writes a
sweep line for every hive standing there -- including the ones nothing was noted
at. We record inspections and treatment runs already; the sweep is the third form
and it covers the yard end to end.

Add `lodge_yard_sweep(courier, yard, observations_by_tag, *, swept_on)` to
`apiary/lodging.py`.

Behaviour:

- Walk the yard in slot order (`Yard.hives_in_slot_order`).
- Build a sweep row for each hive with `findings.sweep_row`, handing it whatever
  observations were noted against that hive's tag. A hive with nothing noted
  against it still gets a row -- `grade_summary` already writes `none` for it.
- Lodge those rows with the inspector registry through `courier`, and keep the
  stamp the registry answers with for each hive.
- Return a `SweepReceipt` (from `apiary.receipts`) carrying the yard name, the
  `swept_on` date, `stamps` keyed by hive tag, and `order` listing the tags in
  the order they were walked.
- A yard with no hives standing in it lodges nothing and comes back with empty
  `stamps` and empty `order`.

The package's existing tests must keep passing.
