Add a lenient bulk reader to the lenient module.

`src/lenient.mjs` can already find the alternative for a label, list a codec's ambiguous
labels, and read one object leniently. Add an exported function

    readLenient(codec, objects)

which reads every object of a batch, in the order given, returning one result per object
of the same shape `read(codec, object)` returns: `{ name, value, label }`.

Fields whose value is `null` are ignored. Exactly one non-null field must remain: an
object with none throws `NoAlternative`, an object with more than one throws `Ambiguous`.
A label the codec does not declare goes through the codec's unknown alternative if it has
one, and otherwise throws `NoAlternative`. An empty batch returns an empty array.

Keep the existing exports unchanged and `node tests/run.mjs` passing.
