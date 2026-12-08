## Mark up an arriving delivery against the racks

When a pallet lands on the bay the cellar hand reads the manifest top to bottom
and writes, beside each line, whether that wine is already on the racks.

Add `reconcile_delivery(cellar, delivery)` to `cellar/intake.py` and export it
from the `cellar` package.

`cellar` is the list of racked bottles. `delivery` is the manifest lines in the
order they were written. Return a list with one entry per manifest line, in the
same order. Each entry is a 3-tuple `(bottle, status, position)` where `bottle`
is the delivery bottle itself and the rest is:

* `("racked", position)` when some bottle in `cellar` matches the line.
  `position` is the `position` of the first matching cellar bottle in racking
  order.
* `("duplicate", None)` when nothing in `cellar` matches, but an earlier line of
  the same delivery does. A line is compared against every earlier line
  regardless of how those earlier lines were marked.
* `("new", None)` when neither.

Two bottles match when `cellar.index.bottle_key` gives them the same value, so
`Domaine Ardenne | clos-du-vent | 2016 | bottle` and
`ARDENNE | Clos du Vent | 2016 | bottle` are the same wine, while the same wine
in a magnum is not.

An empty delivery gives an empty list.
