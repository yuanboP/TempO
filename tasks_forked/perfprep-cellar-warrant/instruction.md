Add `gauge_warrant(slips)` to the caskhall package so callers can write `from caskhall import gauge_warrant`.

A warrant is an ordered list of ullage slips. Each slip is a dict with:

- `cellar`: a cellar name (`west`, `east`, or `vault`)
- `aisle`: a non-empty string
- `cask_no`: a positive integer
- `stated_gallons`: a positive number
- `wet_inches`: a number in `[0, 48]`

Return a list of `Dip` objects, one per slip, in the same order. Each dip must equal what `Desk.dip` produces for that slip on a desk bound to `caskhall.marks.DEFAULT_EXCISE`.

Raise `UnknownCellar` when a slip names a cellar the desk does not assign. Raise `BadSlip` when a slip fails the same checks `Desk.prepare_slip` already applies. An empty warrant returns an empty list.

Leave the existing floor helpers and `dip_cask` behaving as they do now.
