## Record the settled band on every intake line

`IntakeRun.settle()` currently reports, for each delivered lot, whether the
store took it and why not. The office also wants each line to say which band
of the run's blend spec the lot's grade actually landed in.

Add a `band` field to `IntakeLine`. For every line, set it to the label of the
resolved band that contains the lot's screen grade, or `None` when no band
contains it.

Details:

* The band is recorded for **every** line, accepted or rejected. A damp or
  short lot still reports the band its grade falls into.
* Band membership follows the same resolution the rest of the package uses:
  the spec's raw bands are clipped to the spec floor, overlaps go to the lower
  band, and the containing span is half-open (`low <= grade < high`).
* `band` must be the last field of `IntakeLine`, and the existing
  `lot_id`, `mass_kg`, `accepted` and `note` fields keep their current names,
  order and meaning.
* `accepted_mass()` and `rejected_notes()` keep their current behaviour.

Example: with bands `feed 50-58` and `mill 62-68`, a lot at grade 63.0 reports
`"mill"`, a lot at grade 60.0 reports `None`, and a damp lot at 51.0 reports
`"feed"` while still being rejected with note `"damp"`.
