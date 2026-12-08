Add a run proofer to the proof module.

`scriptorium.proof` can already cast a font for a set of runs, code a run against a
font, and list the glyphs of a run a font lacks. Add a function

    proof_runs(runs)

which walks the runs in order and returns a list holding, for each run, that run coded
against a font carrying every glyph seen up to and including that run.

Codes are assigned in first-seen order across the whole document, exactly as
`cast_font(runs)` assigns them. An empty run list returns an empty list; an empty run
codes to an empty list.

Keep the existing functions unchanged and the existing test suite passing.
