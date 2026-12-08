## Statement rows for a run of readings

`meterage.statements` renders a preview line for a single lookup and totals a run of
readings, but nothing turns a run of readings into the rows a printed statement needs.

Add `statement_rows(readings)` to `meterage/statements.py`.

- `readings` is a sequence of `meterage.readings.Reading`.
- Return a list of plain dicts, one per reading, in the same order as the input.
- Each dict has exactly these keys:
  - `account` - the reading's account
  - `plan` - the reading's plan id
  - `kwh` - the reading's kWh
  - `band` - the name of the band that consumption falls in on that plan
  - `charge` - the charge in whole cents for that reading on that plan
- `band` and `charge` must agree with what the rest of the package already reports for
  the same plan id and kWh.
- An empty `readings` returns an empty list.
- Every plan id that appears in `readings` is present in the published catalog.
