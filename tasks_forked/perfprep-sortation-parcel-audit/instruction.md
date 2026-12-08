## Audit trail for a sorted batch

Operations want to be able to explain, parcel by parcel, what the yard decided
about an inbound batch -- not just where each item ended up but which rule put
it there. Today `manifest` gives lanes and `exception_list` gives the hand-sort
pile, and neither shows the reasoning for an ordinary parcel.

Add `audit_batch(yard, parcels)` to `depot/reports.py`.

It returns a list with one row per parcel, in the same order the parcels were
given, where each row is a dict with exactly these keys:

- `tag` -- the parcel's tag
- `service_class` -- the parcel's service class
- `lane` -- the lane the parcel is routed to
- `rule` -- the name of the rule that claimed it, or `None` when no rule fired
  and the yard's fallback lane was used

A batch may mix any of the yard's service classes, and rows must agree with
what `sort_batch` and `exception_list` already say about the same parcels. An
empty batch returns an empty list.
