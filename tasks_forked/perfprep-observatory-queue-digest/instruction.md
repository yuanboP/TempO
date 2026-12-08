## Queue digest

`nocturne/reporting.py` produces one summary per topic. The duty astronomer would
also like a row-by-row verdict on a night's queue.

Add `queue_digest(queue)` to `nocturne/reporting.py`. It takes a list of
`nocturne.model.Observation` and returns a list of dicts, one per observation, in
queue order. Every dict has exactly these keys:

- `ident`, `instrument`, `band` -- copied from the observation
- `status` -- one of `"unknown-band"`, `"over-exposure"`, `"under-exposure"`,
  `"over-airmass"`, `"ok"`
- `headroom_s` -- the instrument's largest allowed exposure minus the
  observation's `exposure_s`, or `None` when the status is `"unknown-band"`

Decide the status with the first rule that applies:

1. the observation's band is not one of the instrument's bands -> `"unknown-band"`
2. `exposure_s` is above the instrument's `exposure` limit maximum -> `"over-exposure"`
3. `exposure_s` is below the instrument's `exposure` limit minimum -> `"under-exposure"`
4. `airmass_x100` is above the instrument's `airmass` limit maximum -> `"over-airmass"`
5. otherwise -> `"ok"`

`headroom_s` is filled in on every row except the `"unknown-band"` ones, including
rows whose status is not `"ok"`; it may be negative.

An empty queue gives an empty list. Leave the existing report functions and the
existing tests as they are.
