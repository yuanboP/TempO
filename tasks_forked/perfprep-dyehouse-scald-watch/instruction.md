## Scald watch

The floor wants a standing check on the day's booking: which lots call for a
bath hotter than the machine ceiling the shift is running at.

Add `scald_watch(shed, day, ceiling_c)` to `dyehouse/planner.py`.

It takes a `DyeShed`, a day string and a ceiling in Celsius, and returns a
list of dicts -- one per lot card booked on that day whose written-up bath
temperature is strictly above `ceiling_c`. Each dict has exactly these keys:

- `lot` -- the lot id
- `shade` -- the shade code on the card
- `bath_c` -- the bath temperature the shade calls for
- `over_by` -- `bath_c` minus `ceiling_c`

Cards at or below the ceiling do not appear. The list is ordered by `over_by`
descending; lots that are over by the same amount are ordered by lot id
ascending.

A day with nothing booked, or nothing over the ceiling, gives back an empty
list. If a card names a shade that is not written up in the swatch book,
raise `UnknownShade` with the shade code.
