## Spectral manifest for a night

The operators want the spectral make-up of a night visible next to the queue
they are actually going to run, instead of having to cross-read the airmass
table against the archive by hand.

Add `spectral_manifest(plan, catalog)` to `observatory/report.py`.

It takes an `ObservingPlan` and a `Catalog` and returns a `list` of `dict`s,
one entry per exposure, in plan order. Each entry has exactly these keys:

- `slot` -- the exposure's slot number
- `label` -- the exposure's label
- `designation` -- the exposure's designation
- `spectral_class` -- the `spectral_class` field of that designation's archive record
- `constellation` -- the `constellation` field of that designation's archive record
- `seconds` -- the exposure's integration time

A plan may queue the same designation more than once; every exposure still gets
its own entry. An unknown designation should surface the same error the rest of
the toolkit surfaces today.

The existing listings in `observatory/report.py` must keep working unchanged.
