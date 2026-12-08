## District advisory sheet

`canalworks.advisories` can already turn a single gauge into a verdict, but the
morning shift wants the whole district on one sheet instead of gauge by gauge.

Add `district_advisories(district)` to `canalworks/advisories.py`.

It takes a `District` (as returned by `canalworks.district.load_district`) and
returns a list with one entry per gate, in the order the gates appear on the
district record. Each entry is a dict with three keys:

- `"gate"` -- the gate's name
- `"verdict"` -- `"raise"`, `"hold"` or `"lower"`, decided the same way
  `advisory_for` decides it, from the gate's reported level and its target
- `"delta"` -- the reported level minus the gate's target, rounded to three
  decimal places

A district with no gates gives back an empty list. Leave the existing functions
in the module as they are.
