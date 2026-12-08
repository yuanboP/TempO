Implement `write_strike_cards` in `dyehouse/kitchen.py`.

Given a house id and a list of lots, return a `StrikeCard` for each
lot, keeping the input order.

Fill each card as follows:

- `lot_ref` is the lot's `ref`
- `shade` is the lot's shade code
- `dyestuff`, `mordant`, `hold_minutes`, and `temp_c` come from the
  recipe that house uses for that shade
- `liquor_l` is `lot.weight_kg` multiplied by that recipe's `liquor_ratio`
- `aftertreat` is `"soap"` when the recipe `klass` is `"reactive"`,
  `"afterchrome"` when the recipe `klass` is `"mordant"`, and `"rinse"`
  for every other klass

If a lot names a shade the house does not have, raise `UnknownShade`
(the same error vat planning already raises). An empty lot list yields
an empty card list.

Leave vat planning, batch checks, mix sheets, and lot preview as they are.
