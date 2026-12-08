# glasshouse

A small climate rule engine for a multi-bay greenhouse.

Sensor readings arrive tagged (`bay.3`, `warm`, `vented`, `sensor.fault`, ...).
A `RuleBook` holds ordered rules; each rule carries a selector expression and
the action its zone controller should take when a reading is selected.

```python
from glasshouse import house_book, dispatch, Reading

book = house_book()
for action in dispatch(book, Reading("r1", "3", ["BAY.3", "warm"])):
    print(action.zone, action.action)
```

## Selector expressions

Whitespace separated terms, all of which must be satisfied:

| form            | meaning                              |
| --------------- | ------------------------------------ |
| `bay.*`         | `*` matches any run of characters    |
| `leaf?`         | `?` matches exactly one character    |
| `bay.{1,2,3}`   | brace alternation                    |
| `!vented`       | the tag set must *not* contain this  |

Tags are compared case-insensitively and surrounding whitespace is ignored.

## Modules

- `glasshouse.selectors` — expression parsing (`compile_selector`, `normalise_tags`)
- `glasshouse.rules` — `Rule`, `RuleBook`, and the `matches(expr, tags)` helper
- `glasshouse.readings` — `Reading` and row loading
- `glasshouse.dispatch` — reading in, actions out
- `glasshouse.audit` — reports over a finished batch
- `glasshouse.preview` — operator-facing views of a book before it goes live
- `glasshouse.presets` — the rule book the nursery ships with

## Tests

```
python3 -m unittest discover -s tests -t .
```
