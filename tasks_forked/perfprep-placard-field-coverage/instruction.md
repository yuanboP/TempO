### Field coverage for a press run

`placard/run.py` should gain `field_coverage(run)`.

A *run* is a list of plate records; each record carries a `"stock"` code and a
`"values"` mapping. The report says, for every field name declared anywhere in
the layout of a stock used by the run, how many plates in the run carry a
usable value for that field.

- The returned mapping has one key per field name declared by any stock the run
  actually uses, ordered alphabetically.
- A plate adds 1 to a field when its `"values"` mapping holds an entry whose
  string form is non-empty once surrounding whitespace is stripped; otherwise it
  adds 0, but the field still appears in the mapping.
- A field a plate's own stock does not declare is untouched by that plate.
- Plates whose stock code is not in the catalogue are left out of the report;
  `placard.stock.UnknownStock` must not escape `field_coverage`.
- `describe_run`, `stock_codes` and `column_split` keep behaving as they do now.

Example:

```python
>>> field_coverage([
...     {"stock": "PLI-090", "values": {"title": "Kettle", "gallery": " "}},
...     {"stock": "PLI-090", "values": {"gallery": "3", "credit": "Gift"}},
... ])
{'credit': 1, 'gallery': 1, 'maker': 0, 'title': 1}
```
