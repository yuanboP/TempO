## Stability report

Add `stability_report(profile_name, samples, tolerance=0.05)` to
`assaylab/reports.py`.

It takes a profile name, a list of `catalog.Sample` records and a relative
tolerance, and returns a dict with exactly three keys:

* `"values"` -- a dict mapping each sample's `ident` to its corrected value
  under that profile, with the keys in the order the samples were handed in.
* `"drifting"` -- a sorted list of the idents whose corrected value sits
  further from the sample's `nominal` than `tolerance` allows, measured the
  same way `readings.deviation` measures it (a deviation exactly equal to
  `tolerance` is not drifting).
* `"worst"` -- the ident with the largest deviation. If two samples tie, keep
  the one that appeared first in the input. For an empty sample list this is
  `None`, `"values"` is `{}` and `"drifting"` is `[]`.

Corrected values must match what the rest of the package reports for the same
sample and profile.

Leave the existing functions in `assaylab/reports.py` alone, and keep the
existing tests passing.
