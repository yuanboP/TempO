Add a level breakdown to the report module.

`src/report.mjs` can already hand back a spool's records, find the first record at a
level, and take the tail of a spool. Add an exported function

    levelCounts(spool)

which returns a plain object mapping each level that appears in the spool to how many
records carry that level.

Levels appear in the returned object in the order they are first seen in the spool. A
spool holding nothing gives an empty object.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
