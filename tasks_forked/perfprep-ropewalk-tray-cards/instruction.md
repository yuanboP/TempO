# Blend cards from sample trays

The walk now takes sample trays from the yarn loft and needs them turned into blend cards against a lay plan.

Implement `card_trays(plan, trays)` in `ropewalk/blend.py`.

- `plan` is a `LayPlan`.
- Each tray is a mapping of spindle mark (string) to a sample weight (number).

For every tray, produce a dict whose keys are **strand keys** (`spindle.strand.key`) and whose values are the sample weights. Resolve each tray key as a spindle mark on the plan. If two marks on the same tray belong to the same strand key, add the weights. Return one card per tray, in the same order as `trays`.

If a mark does not appear on the plan, raise `UnknownMark` from `ropewalk.errors`, with that mark on the exception.

An empty tray becomes `{}`. An empty `trays` sequence becomes `[]`.

Single-mark resolution already lives in `spindle_named(plan, mark)` (`ropewalk.lookup`).
