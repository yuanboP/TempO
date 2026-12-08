## Render a cue sheet

`CueSheet` (`chandler/cues.py`) holds the cue lines but has no way to produce the
sheet the board operator actually reads. Add a `render()` method to it.

`render()` returns a list of `RenderedRow` (`chandler.rows`) -- one row per entry of
`self.lines`, in the same order:

- `cue`, `fixture` and `tint` copied from the line.
- `hex` -- the `hex` of the swatch the rig's profile assigns to that tint.
- `level` -- the line's level put through `clamp_level` (`chandler.levels`).
- `watts` -- `watt_draw(rig.watts_for(line.fixture), level)` from `chandler.levels`,
  rounded to 2 decimal places, using the clamped level.

If a line names a tint the profile does not define, `render()` raises `UnknownTint`
(`chandler.errors`) carrying that tint name. Nothing else about `CueSheet` changes.
