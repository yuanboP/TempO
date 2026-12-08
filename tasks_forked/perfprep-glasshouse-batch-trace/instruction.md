## Add a per-reading trace to `glasshouse.preview`

Operators reviewing a finished batch want to see, reading by reading, which
rules the book selected it with -- not just the totals `glasshouse.audit`
already gives them.

Add a function `trace(book, readings)` to `glasshouse/preview.py`.

It returns a list with one entry per reading, in the order the readings were
handed in. Each entry is a dict with two keys:

- `"reading"` -- the reading's `id`
- `"rules"` -- the ids of every rule in `book` that selects that reading, in
  the order those rules were registered

A reading that no rule selects gets an empty list under `"rules"`. Tag
comparison follows the same conventions as the rest of the package:
surrounding whitespace is ignored and case does not matter.

Example:

```python
from glasshouse import house_book, Reading
from glasshouse.preview import trace

trace(house_book(), [Reading("r1", "3", ["BAY.3", " Warm "])])
# [{"reading": "r1", "rules": ["vent-warm", "log-everything"]}]
```

Leave the existing functions in `glasshouse/preview.py` as they are, and keep
the package's tests passing.
