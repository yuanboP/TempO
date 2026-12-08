Add a bulk encoder to the forms module.

`src/forms.mjs` can already list a shape's fields, describe a shape, and say whether a
shape declares a label. Add an exported function

    encodeRows(registry, name, rows)

which returns one encoded string per row, in the order the rows were given, each
exactly what `encodeOne(registry, name, row)` returns for that row.

An empty row list returns an empty array. A name the registry does not hold throws
`UnknownShape`, and it throws even when the row list is empty.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
