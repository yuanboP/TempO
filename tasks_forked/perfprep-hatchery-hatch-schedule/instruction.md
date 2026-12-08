## Hatch schedule view

`hatchery/report.py` holds the views over a completed placement plan. Add one
more alongside the existing ones:

```python
hatch_schedule(session, plan)
```

It returns a list of dicts, one per placement in `plan`, each with exactly these
keys:

- `"clutch"` -- the clutch code
- `"tray"` -- the id of the tray the clutch was placed in
- `"breed"` -- the clutch's breed
- `"hatch_on"` -- a `datetime.date`: the clutch's `set_on` advanced by the
  breed's incubation days

The rows come back ordered by `"hatch_on"` ascending, ties broken by `"clutch"`
ascending.

A placement whose breed has no row in the site sheet should raise
`hatchery.profiles.UnknownBreed`, which is already what a profile lookup does.

The existing views and tests must keep behaving exactly as they do now.
