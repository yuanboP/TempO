# Lay a coil lot

Add `lay_lot(spec, coils)` to `ropewalk/walk.py`.

Given a `LaySpec` and a sequence of `Coil` values, return a list of
`StruckCoil` values — one per coil, in the same order. Each result must
equal `run_walk(spec, coil)` for that coil.

An empty sequence yields an empty list.

Every coil in the lot is walked under the same spec (yarn, strand count,
twist direction, twist per metre, garnish). Each coil keeps its own tag
and length.
