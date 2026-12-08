# Record the warp span of every punched row

`compile_draft` turns a draft into a `Cardstack`. Every `CardRow` in that stack
already says which shaft it belongs to and where along the warp it starts, but a
row gives no sense of how much cloth it accounts for.

Give `CardRow` a `span` field: the number of warp ends covered by the block that
produced the row.

* For a row produced by a `Pick`, `span` is that pick's own end count.
* For the reed row a `Band` emits, `span` is the total ends of the band,
  including everything nested inside it.
* `Repeat` does not emit a row of its own, so nothing changes there.

`span` should default to `0` so rows built by hand keep working, and the existing
tag / shaft / offset / shafts values must stay exactly as they are. `punch()`
output is unchanged.
