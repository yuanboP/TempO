Add a bulk counter update.

`src/instrument.mjs` can already record a hit, a run of hits and a failure. Add a
function

    recordCounts(client, counts)

which takes an object mapping counter names to increments, records each one, and
returns the number of counters it recorded.

Every entry must reach the transport as a point with that name, that value, and
kind `"count"`, in the order the object's keys are given. An empty object records
nothing and returns zero. A negative or zero increment is recorded like any other
value.

Export `recordCounts` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
