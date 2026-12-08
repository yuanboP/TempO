Add `hoist_sketch(loft, sketch, wind)` to `sail_loft/jobs.py`.

Yard jobs already hoist sails that live in the plan chest under a name.
A sketch is the same line-oriented notation those plans store: `LUFF`,
`LEECH`, `FOOT`, and optional `GORES`.

`hoist_sketch` must hoist the sail described by `sketch` under `wind`.
The return value is a dict with keys `drive`, `heel`, `area`, and
`reefed`. For a sketch that is exactly the notation stored under a
named plan, the dict must equal the result of `hoist_named` for that
plan and the same wind.

A sketch the loft cannot read must raise `SketchError`.

Calling `hoist_sketch` twice with the same loft, sketch, and wind must
return equal dicts. Sketches that describe different shapes must not
share an `area`.
