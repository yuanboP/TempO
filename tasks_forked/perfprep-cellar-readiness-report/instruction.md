## Readiness report

The cellar keeper wants one sheet that says how each bottle in the book is drinking
right now, rather than reading the drinking-window table and doing the arithmetic by hand.

Add `readiness_report(book, bottles, as_of)` to `cellar/reports.py`.

It takes a `CellarBook`, an iterable of `Bottle`, and a year, and returns a list of
dictionaries -- one per bottle, ordered by `code` -- with exactly these keys:

- `code` -- the bottle's code
- `varietal` -- the bottle's varietal
- `years_stored` -- full years down as of `as_of`, never below zero
- `window` -- `"early"` below the varietal's minimum years, `"past"` above its maximum,
  `"ready"` anywhere in between (both ends inclusive)
- `at_peak` -- `True` when `years_stored` equals the varietal's peak year
- `traits` -- the varietal's traits, as a list, in the order the profile carries them

Bottles may arrive in any order; the report always comes back sorted by `code`.
The package's existing tests must keep passing.
