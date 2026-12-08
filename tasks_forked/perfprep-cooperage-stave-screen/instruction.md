The stave truck arrives with mixed blanks destined for several orders.

Add `fitting_blanks(loft, order, blanks)` to `caskloft/shop.py`.

The function returns the blanks that dress to `order`, in the same
order they sit on the truck.

A blank dresses to the order exactly when `blank_dresses(blank, order)`
is true. Blanks that do not dress stay on the truck and must not
appear in the result.

Use the same calling shape as `raise_cask` and `char_pass`:
`(loft, order, blanks)`.

Do not mutate `blanks` or `order`.
Return the same blank objects that were passed in; do not copy or
rebuild them.
An empty truck yields an empty list.
