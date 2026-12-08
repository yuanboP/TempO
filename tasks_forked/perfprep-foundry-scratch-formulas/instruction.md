## Scratch formulas

Right now the only way into a charge program is `Refinery.program(name)`, which
insists the formula already be written to the store. On the pour-room floor a
metallurgist types a few lines into the shift console, wants numbers back for a
heat, nudges a part weight, and looks again -- none of that belongs in the store.

Add two methods to `Refinery`:

- `program_from_source(source)` returns a `ChargeProgram` built from the formula
  text `source` handed straight in. Its `origin` is the string `"<scratch>"`;
  its name, temper, notes, ceilings and settled fractions are whatever the text
  says. Malformed source raises `FormulaError`, as it does everywhere else.
- `charge_from_source(source, tonnage)` returns the element -> kilograms mapping
  for a heat of `tonnage` tonnes of that formula. For a given text it must agree
  with `charge(name, tonnage)` for the same text written to the store under
  `name`.

A scratch formula is not a filed formula, so `shelved()` goes on listing the
names of stored formulas only.
