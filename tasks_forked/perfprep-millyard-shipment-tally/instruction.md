## Shipment tally

When a truck is loaded the office wants one line per board saying which grade
band that board is going out under, so the bill of lading can be written
straight off the stack.

Add `tally_shipment(bench, bands, boards)` to `millyard/grading.py`.

It returns a list with one entry per board, in the order the boards were
handed in. Each entry is a `(tag, band_name)` pair where `band_name` is the
name of the first band in `bands` whose rule takes the board, or `None` when
no band takes it.

Bands are read in the order they are given: a board is reported under the
first band that takes it, even where a later band would take it as well. An
empty `bands` gives every board a `None`; an empty `boards` gives an empty
list.
