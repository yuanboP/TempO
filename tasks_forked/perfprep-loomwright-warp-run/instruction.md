Add a run weaver to the pattern module.

`src/pattern.mjs` can already weave one pick, say whether a row repeats a thread, and
say whether a row is mirrored. Add an exported function

    warpRun(rows)

which weaves every row of a run, in the order given, returning one woven row per input
row -- each exactly what `pick(row)` returns for that row.

Each woven row must be its own array: changing one must not change another. An empty
run returns an empty array, and an empty row weaves to an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
