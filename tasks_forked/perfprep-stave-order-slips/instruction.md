# Named order slips

The loft already houses billets against croze objects. Clerks write **order
slips** that name those billets by brand legend — the string `brand_legend`
returns for a croze — together with a stave count.

Add `apply_order_slips(loft, slips)` in `crozeloft/slips.py`.

- `loft` is a `Loft`.
- `slips` is a sequence of mappings. Each mapping's keys are brand-legend
  strings and each value is a positive integer stave count.
- Return a new list with one inner list per slip, in the same order as
  `slips`. Each inner list holds a `Fill(billet, count)` for every item in
  that slip, in that mapping's iteration order.
- If a legend is not housed in the loft, raise `UnknownBrand` (a `KeyError`
  subclass) whose first argument is the unknown legend string.
- An empty slip becomes an empty inner list. An empty `slips` sequence
  becomes an empty list.
- Reject a non-positive or non-integer count with `ValueError`, the same
  rule `check_count` already applies.
- Leave loft housing, shop helpers, and hoop helpers behaving as they do
  today.
