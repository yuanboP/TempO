# Keel passes

When a keel is ready to drop on the ebb, the staithe hands the
keelmaster a pass for every wagon tipped into that keel.

Add `Yard.issue_keel_passes(wagons)` returning one `DetachedFace`
per wagon, in the given order.

The face for wagon `w` must be the face left by entering `w` on a
tally board with face `"pass"`: same `wagon_id`, `chaldrons`,
`pegs`, and `binding` that `fill_board` writes for that entry.

A pass already returned must stay as it was. Mutating
`passes[i].pegs` must leave `passes[j].pegs` untouched. A later
`tip_wagon`, `mark_keel`, or `note_trim` on the same yard must not
rewrite a pass that has already been handed over.

`tip_wagon`, `mark_keel`, and `note_trim` must keep their present
results.
