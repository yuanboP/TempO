## Yard vitality digest

`apiary.vitality` already scores one colony at a time. Add a yard-level view of
the same thing.

Add `digest_yard(session, yard)` to `apiary/vitality.py`.

It takes a live `LinkSession` and a `Yard` and returns a plain dict:

```python
{
    "yard": "elm-row",
    "entries": [
        {"hive_id": "h-01", "score": 0.8134, "band": "strong"},
        {"hive_id": "h-02", "score": 0.2600, "band": "frail"},
    ],
    "weakest": "h-02",
}
```

Rules:

* `entries` holds one dict per hive of the yard, ordered by `hive_id` ascending.
* `score` is `vitality_score` applied to the hive's current gauge reading and the
  hive record; `band` is `band(score)`.
* `weakest` is the `hive_id` of the lowest-scoring entry. Ties go to the smaller
  `hive_id`. For a yard with no hives, `weakest` is `None` and `entries` is `[]`.
* `yard` is the yard's name.

The existing tests must keep passing.
