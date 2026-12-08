## Preview the shade gamut of an order

Before a commission is booked in, the shade room wants to see the range each lot
can actually reach on the standard water ladder.

Add `preview_gamut(order)` to `dyeworks/blending.py`.

It returns one preview per lot, in the order the lots appear on the commission.
A preview is a `GamutPreview` namedtuple, defined in the same module, with the
fields `lot_id`, `floor`, `ceiling`, `steps`:

* `lot_id` -- the lot's id.
* `steps` -- the lot's density at every ratio in `WATER_STEPS`, in ladder order:
  the same numbers `ramp_density` reads back for that lot.
* `floor` -- the smallest number in `steps`.
* `ceiling` -- the largest number in `steps`.

An order with no lots previews as an empty list.
