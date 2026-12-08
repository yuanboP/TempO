## Per-pick tension report

`loomworks/reports.py` already carries `run_summary` and `shaft_load_report`,
which both report one row per draft. The floor supervisor wants the same
information broken out per pick, so she can see where the beam is loaded
hardest during a run.

Add a third function to `loomworks/reports.py`:

```python
pick_tension_report(run, registry) -> list[dict]
```

It returns one dict per pick in `run.picks`, in pick order. Each dict has
exactly these keys:

* `pick` — the pick's `index`
* `draft_id` — the draft that pick weaves
* `step` — the pick's treadling `step`
* `raised` — how many warp ends stand up in that step's shed
* `max_float` — the longest unbroken stretch of raised ends in that step's shed
* `tension` — `round(run.base_tension * (1 + raised / ends), 4)`, where `ends`
  is the number of warp ends in that pick's draft

A run mixes several drafts, and different picks of the same draft may use
different treadling steps. Every draft a run references is in the registry.

Leave the existing functions and the existing tests alone.
