# Flotation slips

The loft clerk needs a flotation slip for every stopper on a press.

Add `flotation_slips(shift, stoppers)` to `corkmill.slips`.

- `shift` is a `PressShift`.
- `stoppers` is a sequence of `Stopper` values, in clerk order.

Return a list of dicts, one per stopper, same order. Each dict has:

| key | meaning |
| --- | --- |
| `mark` | the stopper's mark |
| `grade` | bark grade on that stopper's stand flotation table |
| `sink_limit` | sink limit (mm) on that table |
| `pass` | `True` when the stopper's buoyancy is greater than or equal to the table's `float_floor`, otherwise `False` |

An empty `stoppers` sequence returns an empty list.

A stand flotation table is the forest-office table for `stopper.stand_id`. Grading, crown punching, and waxing already resolve tables while working a shift; slips must agree with those tables for the same stopper.
