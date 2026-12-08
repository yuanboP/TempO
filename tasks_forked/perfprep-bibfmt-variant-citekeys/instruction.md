Add a bulk inline renderer to the inline module.

`bibfmt.inline` can already fetch one record, render an inline citation from a
record, and render a single citation by key. Add a function

    render_many(authority, keys)

which returns one rendered inline citation per key, in the order the keys were
given, formatted exactly as `render(key, record)` formats it.

A key the authority does not know renders as `f"({key}?)"` and does not stop the
run. The same key may appear many times and renders each time. An empty key list
returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
