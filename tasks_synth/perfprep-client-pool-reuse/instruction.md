Add a health sweep.

`src/health.mjs` can already check one path and summarise a set of results. Add a
function

    checkAll(client, upstreams)

where `upstreams` is an array of `{ host, path }` entries. It probes each one and
returns an array of `{ host, path, healthy }` in the same order, where `healthy` is
true when the response status is 200.

Several entries may name the same host, and the result must carry one entry per
input, in order. An empty array returns an empty array.

Export `checkAll` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
