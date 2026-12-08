## Write the topping sheet

`barrelhouse.topping.topping_plan(registry, day)` is a stub. Fill it in.

The cellar master carries the sheet down the floor and tops up whatever has
fallen away from the bung. The sheet lists every cask whose topping state on
cellar day `day` is `due` or `urgent`; casks that are `steady` or `watch` are
left off.

Return a list of dicts. Each entry describes one cask and has exactly these
keys:

- `code` -- the cask's code
- `rack` -- the rack it sits in
- `state` -- its topping state, `"due"` or `"urgent"`
- `ullage_mm` -- its ullage in millimetres
- `litres_needed` -- `ullage_mm * 0.35`, rounded to two decimal places

The sheet is ordered so the worst cask is walked first: `urgent` entries before
`due` entries, then by `ullage_mm` from largest to smallest, then by `code`
in ascending order.

If nothing is due, return an empty list.
