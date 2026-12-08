## Fender manifest for the night list

The dockhands want a printed sheet telling them what to hang over the side before
the visitors come in, so add a new module `marina/manifest.py` exporting:

```python
def fender_manifest(vessels):
    ...
```

`vessels` is a list of `marina.vessels.Vessel`. Return a list of dicts, one per
vessel, sorted by `name` (plain string order):

```python
{
    "name": vessel.name,
    "class_code": vessel.class_code,
    "fenders": <int>,
    "min_clearance_m": <float>,
}
```

`fenders` is `marina.rules.fender_count` for the vessel's hull class profile, and
`min_clearance_m` is `marina.rules.clearance_for` for the same profile. `class_code`
is echoed back exactly as the vessel recorded it.

The same vessel may appear on the list under several hull classes across the season,
and a night list is usually a lot of boats off a handful of classes, so the sheet
should read the same way whether the pontoon is half empty or full.
