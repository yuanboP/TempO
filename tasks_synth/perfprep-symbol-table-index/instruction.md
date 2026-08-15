Add a subtree query.

`confload.query` can already report how deep a key sits, how many settings a
document holds, and whether any value contains some text. Add a function

    under(config, prefix)

which returns every setting whose dotted key sits under `prefix`, as a list of
`(dotted_key, value)` pairs in document order.

A key is under a prefix when it starts with that prefix followed by a dot, so
`under(config, "server")` includes `server.port` and `server.tls.enabled` but not
`server` itself and not `servers.port`. An empty prefix returns every setting. A
prefix nothing sits under returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
