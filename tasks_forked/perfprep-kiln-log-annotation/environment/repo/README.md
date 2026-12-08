# kilnworks

Firing schedules for a small production pottery.

A *profile* is a stack of ramp-and-hold segments written one per line as
`target/rate/hold`. `CurveLibrary` holds the profiles a kiln is cleared to run
and hands out the minute-by-minute setpoint table each one expands to.
`kilnworks.analysis` answers the questions the shop asks about a schedule
before it commits a kiln to it; `kilnworks.preview` is what the shop floor
terminal calls when someone wants to eyeball a single number.

Run the tests with `python3 -m unittest discover -s tests -t .`.
