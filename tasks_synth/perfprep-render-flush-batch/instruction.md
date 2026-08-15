Add a bulk style update to the theme module.

`src/theme.mjs` can already paint one element, highlight one and reset one. Add a
function

    applyStyles(renderer, updates)

where `updates` is an object mapping element ids to style objects, for example
`{ header: { color: "red" }, body: { color: "blue", margin: "0" } }`. It applies
every property to its element and returns the number of writes it made.

Properties must reach the surface in the order the ids are given and, within an id,
in the order the properties are given -- so a property written twice ends up with
the value written last. An empty update makes no writes and returns zero, and an id
with an empty style object contributes nothing.

Export `applyStyles` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
