## Inversion report for a booked firing

The packers unload a kiln shelf at a time and want to know, for each piece in
the chamber, the minute at which the firing passed that piece's silica
inversion temperature.

Add a method to `kilnworks.firing.Firing`:

```python
firing.inversion_report(wares)
```

`wares` is an iterable of `kilnworks.wares.Ware`. Return a list of
`InversionEntry` records -- a `namedtuple` with fields `ref`, `shelf`,
`minute`, added to `kilnworks/reports.py` alongside the other report records.

Behaviour:

* One entry per ware, in packing order: shelf ascending, then `ref`
  ascending.
* `minute` is counted from ignition and must agree with
  `kilnworks.query.crossing_minute(firing.recipe, ware.inversion_c)` for that
  ware.
* If the firing never reaches a ware's `inversion_c`, its `minute` is `None`.
* An empty `wares` iterable gives an empty list.

Existing tests must keep passing.
