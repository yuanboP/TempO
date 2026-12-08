## Honour diversion rules when routing a batch

A `SortPlan` already carries the site's standing diversion rules, but nothing in
the plan acts on them -- today they are only rendered as text by
`explain_diversions`. Operations want the plan itself to apply them when a whole
batch comes off the induction line.

**Add `Assignment` to `sortation/plan.py`.** A frozen dataclass with three
fields: `parcel_id`, `chute_code` (a chute code or `None`) and `reason` (a string
or `None`). Export it from `sortation/__init__.py`.

**Add `SortPlan.route_all(parcels)`.** It takes an iterable of `Parcel` and
returns a list of `Assignment`, one per parcel, in the order the parcels arrived.
For each parcel, in this order:

1. If a diversion rule's `when` mask covers the parcel's destination, the parcel
   is assigned to that rule's `to_chute` and `reason` is that rule's `reason`.
   When several rules cover the destination, the first one in declaration order
   wins.
2. Otherwise the parcel is assigned by the plan's normal chute matching and
   `reason` is `None`.
3. If neither step produces a chute code, `chute_code` is `None` and `reason` is
   `"unroutable"`.

Notes:

- A diversion may name a chute code that is not in the plan. Record it exactly as
  the rule gives it; `route_all` does not validate it.
- An empty batch gives an empty list.
- A plan with no diversion rules must give, for every parcel, the same chute
  `route` gives it.
- `route`, `load_table` and `over_capacity` must keep returning what they return
  today.
