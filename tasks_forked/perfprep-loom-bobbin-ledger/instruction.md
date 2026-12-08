## Bobbin ledger for the winding room

When a dressed warp comes down off the rack the winding room works from a paper
ledger. Today the floor only hands them `dressing_summary`, which names the
anchor strand and nothing else, so every bobbin gets matched up by hand.

Add `bobbin_ledger(session, warp)` to `loomworks/dressing.py`.

It returns a list of dicts, one per strand of `warp`, in slot order. Each dict
holds:

- `bobbin` -- `"B"` followed by the line's running number as four digits, the
  first line being `"B0001"`
- `tag` -- the tag the strand is booked under on the floor (the warp's shade key
  cut to its first ten characters, then `/`, then the strand's slot as three
  digits)
- `fibre` -- the strand's fibre
- `twist` -- the strand's twist
- `dye_lot` -- the strand's dye lot

A warp with no strands gives an empty list. The rest of `loomworks` keeps
working as it does now.
