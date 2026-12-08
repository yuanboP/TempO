## Shade banding

`dyehouse.sorting` can already split lots once somebody else has measured them.
We want it to do the measuring as well.

Add `sort_shades(lots, illuminant, tolerance)` to `dyehouse/sorting.py`.

- `lots` is a sequence of `Lot` records, each holding a `lot_id` and a 31-point
  reflectance curve.
- Walk the lots in the order given and read each one's Lab colour under
  `illuminant`.
- Keep a list of bands. The first lot opens band 0 and becomes that band's
  anchor. Every later lot joins the first band whose anchor lies within
  `tolerance` delta-E of it; if no band matches, the lot opens a new band at
  the end of the list and becomes that band's anchor.
- Return a list of bands, in the order the bands were opened, each band being a
  list of lot ids in the order the lots were seen.
- `sort_shades([], ...)` returns `[]`.

Delta-E here is the plain Euclidean distance between two Lab triples, which is
what a bench already hands you.
