## Channel tables over a run of frames

`stagecast.report.extremes` summarises a single channel across many frames, and
`stagecast.access.snapshot` lays several channels of one frame out side by side.
Nothing yet gives several channels across many frames.

Add `channel_table(layout, frames, labels)` and a `ChannelTable` dataclass to
`stagecast/report.py`.

`channel_table` returns a `ChannelTable` with:

- `.station` -- the layout's station id.
- `.labels` -- a tuple holding, in the order the caller passed them, the
  layout's own spelling of each label. A label the layout does not answer to
  keeps the caller's spelling.
- `.stamps` -- a tuple of the frames' `stamp` values, in frame order.
- `.rows` -- one tuple per frame, in frame order, each the same length as
  `.labels`. Entry `i` is that frame's value for `labels[i]`; it is `None` when
  the layout has no such channel, or when the frame is short that slot.

Labels resolve the way they do elsewhere in the package: letter case, wrapping
space and the `_`/`-`/`.` separators are all ignored, and channel aliases
resolve to their channel.

`ChannelTable.column(label)` returns the tuple of values standing under that
column. It matches `label` against the entries of `.labels` with the same
folding of case, wrapping space and separators (it has no layout to consult, so
aliases do not resolve here), and raises `KeyError` when no entry of `.labels`
matches.

Suspect frames are *not* filtered out -- every frame handed in gets a row.
No frames gives empty `.rows` and `.stamps`; no labels gives one empty tuple
per frame.

Worked example:

    layout = FrameLayout("GRN-04", (
        ChannelSpec("stage_m", "m", ("Stage Height", "level")),
        ChannelSpec("discharge_cms", "m3/s", ("flow",)),
    ))
    frames = [Frame(10, (1.4, 8.5)), Frame(20, (1.6,))]

    table = channel_table(layout, frames, ["level", "flow", "turbidity"])
    table.labels        # ("stage_m", "discharge_cms", "turbidity")
    table.stamps        # (10, 20)
    table.rows          # ((1.4, 8.5, None), (1.6, None, None))
    table.column("STAGE-M")        # (1.4, 1.6)
    table.column("turbidity")      # (None, None)
    table.column("flow")           # KeyError: the column is headed discharge_cms
