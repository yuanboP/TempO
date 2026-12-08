## Add a per-occurrence run trace

`audit_program` reports one row per *segment*, so a segment written with
`repeat: 3` collapses into a single row and the kiln operator cannot tell which
pass through the loop they are standing in front of.

Add `trace_run(kiln, program)` to `kilnplan/audit.py`. It returns a tuple with
one entry per expanded occurrence, in firing order. Each entry must be a
`RunStep` -- a `typing.NamedTuple` defined in `kilnplan/audit.py` -- with these
fields, in this order:

- `position` -- index of the segment inside `program.segments`
- `occurrence` -- 1-based counter within that segment's repeats
- `label` -- the segment's label
- `target_c` -- the segment's target temperature
- `start_minute` -- elapsed minutes from the start of the program to the moment
  this occurrence begins
- `findings` -- the tuple of findings for that occurrence, exactly as
  `audit_program` reports them for the segment

`start_minute` follows the same duration model `program_minutes` uses: the
program starts at `AMBIENT_C`, each occurrence's duration is
`segment_minutes(segment, start_c)`, and the temperature entering the next
occurrence is the previous occurrence's `target_c`. The first entry therefore
has `start_minute == 0`.

Export `trace_run` and `RunStep` from the `kilnplan` package.

Leave the existing behaviour and the existing tests alone.
