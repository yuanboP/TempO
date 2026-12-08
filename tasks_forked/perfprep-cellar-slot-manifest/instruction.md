## Slot manifest for a cellar walk-through

`cellar.reports` can total bottles by appellation and pull out the large
formats, but there is nothing that prints the cellar in physical order for
somebody walking the aisles with a clipboard.

Add `slot_manifest(bottles)` to `cellar/reports.py`.

It returns a list of strings, one per bottle, in the order the bottles were
given. Each line is three fields separated by two spaces:

    "{slot}  {appellation}  {vintage}"

* `slot` is the physical slot label, the same one `large_formats` prints.
* `appellation` is the canonical appellation label for that bottle -- the same
  label `appellation_totals` counts it under.
* `vintage` is the four digit year, or `----` when the bottle has no vintage.

So a 2016 Gigondas in slot A01 renders as::

    A01  Cotes Du Rhone / Gigondas  2016

and a non-vintage Chinon in slot B02 renders as::

    B02  Loire / Chinon  ----

Leave the existing reports alone.
