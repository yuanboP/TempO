## Pick manifest

`loomworks.report` describes a draft as a whole. A weaver dressing the loom
wants the same draft laid out one pick at a time, so the sequence can be read
off the page while treadling.

Add `pick_manifest(draft)` to `loomworks/report.py`. It returns a list with one
dict per pick, in weaving order. Each dict has exactly these keys:

- `pick` -- the zero-based pick number
- `shafts` -- the shafts raised for that pick, ascending, as a tuple
- `warp_up` -- how many warp ends are raised for that pick
- `float` -- the longest run of like-facing ends in that pick
- `selvage` -- `"left"` or `"right"`, the side the shuttle enters from
- `weft` -- the weft colour for that pick

For example, on `twill_draft("t", shafts=4, ends=8, picks=4)` the first entry is

    {"pick": 0, "shafts": (0, 1), "warp_up": 4, "float": 2,
     "selvage": "left", "weft": "madder"}

A draft with no picks gives back an empty list. Drafts that cannot be woven
raise `DraftError`, as everywhere else in the package.
