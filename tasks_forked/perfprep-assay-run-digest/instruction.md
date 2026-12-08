## Run digest for a sampling run

`assay/digest.py` currently rolls up verdicts that somebody else has already
produced. Field staff want the same shape of answer starting from the raw
readings instead, so add a new entry point to that module:

```python
run_digest(schedule_id, station, readings) -> dict
```

Grade every reading in `readings` against limit schedule `schedule_id` for
`station`, then return one summary per analyte:

```python
{
    "chloride": {"count": 12, "exceedances": 3, "worst_band": "action"},
    "nitrate":  {"count": 12, "exceedances": 0, "worst_band": "clear"},
}
```

* `count` is how many readings named that analyte.
* `exceedances` is how many of those crossed a ceiling.
* `worst_band` is the most severe band any of that analyte's readings reached,
  ranked the way `assay.bands` ranks bands, and `"clear"` when none of them
  crossed a ceiling.
* Analyte keys appear in the order each analyte is first seen in `readings`.
* An empty `readings` sequence gives back an empty dict.

Grading must agree reading-for-reading with the rest of the package: the same
schedule clauses, the same station-class matrix adjustments, the same unit
conversion and the same drift correction.
