# Claim unlabeled falls against the hung loft

A fall sometimes comes up the yard without a purchase tag. The loft
already knows how to tell whether a hung purchase accepts a fall
(`Loft.accept`, `hoist_fall`, the tally book, `inspect_strop`). Clerks
now need the inverse: every hung purchase that would accept that fall.

Implement `eligible_purchases(loft, fall)` in `blockloft/loft.py`.

- `loft` is a `Loft`. `fall` is a specifier string in the same token
  form `CompiledReeve.match` already consumes.
- Return a list of `FallHit` objects, one per matching hung purchase,
  in the order those purchases were hung.
- Each `FallHit` has `tag` (the purchase tag), `recipe` (the purchase
  recipe string), and `binds` (the dict a successful match produces).
- If nothing hung accepts the fall, return an empty list.
- Do not hang or unhang purchases. Do not change a purchase's tag,
  recipe, station, or `reeve`.
- Each returned `binds` must be a `dict`. Mutating that dict later
  must not change the result of a subsequent call.
