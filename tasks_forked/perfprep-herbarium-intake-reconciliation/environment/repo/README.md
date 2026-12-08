# herbarium

A small catalogue for mounted herbarium sheets.

- `herbarium/model.py` -- the `Sheet` record.
- `herbarium/traits.py` -- the trait vocabulary and the taxon filing form.
- `herbarium/keys.py` -- profile keys and `KeyTable`.
- `herbarium/catalogue.py` -- the shelved collection.
- `herbarium/review.py` -- curatorial review helpers.
- `herbarium/intake.py` -- batches arriving from partner institutions.

Run the tests with `python3 -m unittest discover -s tests -t .`.
