# Yarn gauges for heckled lots

The heckling room now sends `YarnSample` records that need a twist
residual taken against an alley of the walk.

Add `gauge_yarn(walk, alley_id, sample)` to `cordage/proof.py`.

`sample` is a `YarnSample`. On success return a `YarnGauge` whose
fields are:

- `tag` — `sample.tag`
- `diameter_mm` — `sample.diameter_mm`
- `twist_residual` — `jenny.twist_against(sample.diameter_mm, sample.fibre)`
  for a jenny aligned on that alley
- `jenny_serial` — that jenny's `serial`

Raise `InvalidSample` when `sample.diameter_mm` is less than or equal
to zero. Raise `UnknownAlley` when the walk has no berth for
`alley_id`, matching `proof_coil`.

Callers invoke `gauge_yarn` for each sample as lots arrive from the
heckling room.
