# Mixed-grade drift report

The melt shop used to pour one grade per shift, so every rollup in
`meltworks/reports.py` takes a single recipe (or a single grade name) plus the
heats from that shift. The new docket interleaves grades: heats come off the
caster in arrival order and each one carries the name of the grade it was
poured to.

Add `drift_report(entries)` to `meltworks/reports.py`.

`entries` is a sequence of `(grade_name, heat)` pairs in arrival order.
`grade_name` is a key of the grade registry; `heat` is a `meltworks.assay.Heat`.

Return a dict with exactly three keys:

- `"verdicts"` -- the `Verdict` for each entry, in arrival order, judged
  against the grade named in that entry.
- `"by_grade"` -- `{grade_name: {"accept": n, "rework": n, "reject": n}}`,
  holding only the grade names that actually appear in `entries`.
- `"flagged"` -- the `heat_id` of every entry whose verdict status is not
  `"accept"`, in arrival order.

`drift_report([])` returns `{"verdicts": [], "by_grade": {}, "flagged": []}`.
A grade name may repeat any number of times and in any order, and the same
heat may appear more than once.

Leave the existing rollups as they are.
