Add a stack to the combine module.

`src/combine.mjs` can already pair two frames up, list the keys two frames share, and
pick the widest of a list. Add an exported function

    stack(frames)

which returns one row per key of the combined index, each row being the key followed by
that key's reading in every frame, in the order the frames were given:

    [key, reading in frames[0], reading in frames[1], ...]

The combined index is the keys of the first frame, then any key a later frame adds that
no earlier frame had. A frame that lacks a key contributes `null` for it. An empty frame
list returns an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
