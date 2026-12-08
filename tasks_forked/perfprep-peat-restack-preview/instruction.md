# Restack preview

Add `preview_restack(clamp, slips)` in `peatworks/restack.py`.

The yard clerk needs to see which sods already on a drying clamp would be
paired with a proposed list of intake slips if a restack were applied.

Behaviour:

- Take a `Clamp` and a sequence of `Slip` values.
- Return a list with one entry per slip, in that same order.
- The entry is the `Sod` still on `clamp` whose `iron_brand()` equals the
  slip's `brand`, or `None` when no unused sod on the clamp bears that brand.
- Each sod may be paired with at most one slip.
- When several unused sods share a brand, pair the one nearest `clamp.head`,
  walking each lift's `under` link.
- After the call, the clamp must hold the same lift objects, the same `under`
  links, and the same sod on each lift.

Leave `restack`, `cart_off`, and `move_brands` as they are.
