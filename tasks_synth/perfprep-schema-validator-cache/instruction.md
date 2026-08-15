Add bulk validation.

`shapecheck`'s bulk module can already count the invalid documents in a list and
find the first one. Add a function

    validateAll(schema, documents)

which validates each document against the schema and returns an array of results,
in the same order as the input.

Each result is the array of error messages for that document, exactly as `validate`
would return it -- an empty array where the document is valid. An empty input array
returns an empty array.

Export `validateAll` from the package entry point. Keep the existing functions
unchanged and the existing tests passing.
