## Annotate a controller log against its firing profile

The shop pulls a thermocouple dump off the controller after every firing and wants
to read it next to what the schedule asked for at each minute.

Add `annotate_log(library, profile_name, entries)` to `kilnworks/analysis.py`.

- `library` is a `CurveLibrary`, `profile_name` names a profile held by it, and
  `entries` is a list of `LogEntry` values of the kind `kilnworks.logs.parse_log`
  produces.
- Return a list of `kilnworks.logs.Reading` values, one per entry and in the same
  order, carrying that entry's `minute` and `observed_c` through unchanged.
- `target_c` is the setpoint the named profile commands at that entry's minute.
  Minutes at or before the start read as ambient; minutes past the end of the
  schedule read as the final setpoint.
- `deviation_c` is `observed_c - target_c`, rounded to 4 decimal places.
- An empty log annotates to an empty list.

The package's existing tests must still pass.
