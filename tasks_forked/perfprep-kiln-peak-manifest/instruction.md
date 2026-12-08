## Peak manifest for a scheduler

`Scheduler` in `kiln/schedule.py` already answers `day_plan`, `bay_load` and
`overruns` for the bookings it holds. Studio staff want one flat listing they can
pin to the wall.

Add a `peak_manifest()` method to `Scheduler`. It takes no arguments and returns
a list of `(piece_id, peak_c, total_minutes)` tuples:

- one row per booking the scheduler holds whose profile the library defines;
- a booking naming a profile the library does not define is left out entirely;
- `peak_c` and `total_minutes` are the peak temperature and the run length of
  that booking's firing profile;
- rows are ordered by `peak_c` descending, then by `piece_id` ascending.

Two bookings of the same profile each get their own row. Existing methods and
tests must keep behaving exactly as they do now.
