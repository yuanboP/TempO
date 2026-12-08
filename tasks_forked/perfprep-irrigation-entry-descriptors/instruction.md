## Descriptor fields on recorded entries

Operators reconcile loose entry rows against district maps long after a run is
closed, and a bare row does not say which channel it came from.

Give every entry appended by `IrrigationRun.record` three further keys, on top of
the ones it already stores:

- `channel` - the channel path of the run's locator, written the way district maps
  write it, e.g. `H3.NORTH/lat-7/gate-12`
- `district` - the locator's district, e.g. `H3`
- `tier` - the delivery tier for the locator's service class (`primary`,
  `secondary` or `tail`)

The values must agree with the ones a run report already shows for the same run.

Everything else about `record` stays as it is: `sequence` keeps counting from 1,
`minutes`, `flow_rate` and `note` keep their meanings and defaults, and the object
returned by `record` is still the same object appended to `run.entries` - so the
new keys are visible through both.
