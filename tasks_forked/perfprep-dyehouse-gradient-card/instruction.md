## Gradient cards

The bench wants a gradient card: one recipe read back at a run of loads, so a
dyer can see how the shade moves as the bath is charged harder.

Add `blend_series(recipe, loads)` to `dyehouse/blending.py`.

- `recipe` is a `Recipe`; `loads` is a sequence of numbers.
- Return a list holding one reading per load, in the order the loads were given.
- A reading is the same six-channel tuple that a single strike of that recipe at
  that load reads back.
- `loads` may repeat a value, may contain `0.0`, and may be empty; an empty
  `loads` gives `[]`.
- A gradient card is a bench aid, not production work: it must leave the lot
  journal untouched.
- The rack has to be usable afterwards -- a lot struck after a card reads the
  same as one struck before it.

The package's existing tests must keep passing.
