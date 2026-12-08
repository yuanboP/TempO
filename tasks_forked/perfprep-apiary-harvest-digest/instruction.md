# Add a per-band harvest digest

The season report needs one more rollup alongside the ones already in
`apiary/rollup.py`.

Add `harvest_digest(survey, hives, harvests)` to `apiary/rollup.py`.

It returns a list of `BandDigest` rows (already defined in `apiary/records.py`
as `band`, `hive_count`, `total_frames`, `mean_frames`), one row per forage band
that at least one hive on the roster sits in, sorted ascending by band code.

For each band:

- `hive_count` is how many hives from `hives` fall in that band.
- `total_frames` is the sum of `frames` over the harvest records belonging to
  those hives.
- `mean_frames` is `total_frames / hive_count`, rounded to two decimals.

Notes:

- A band with hives but no harvest records still gets a row, with
  `total_frames` of `0`.
- Harvest records whose `hive_id` is not on the roster are ignored.
- An empty roster gives an empty list.

`hives` and `harvests` may be any iterable of the record types in
`apiary/records.py`.
