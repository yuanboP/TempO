# placard

Layout sources for museum placard stock, and the press that prints them.

- `placard/stock.py` -- the stock catalogue
- `placard/layout.py` -- the layout source reader
- `placard/registry.py` -- compiled stock entries
- `placard/press.py` -- rendering plate records
- `placard/gauge.py` -- measurements taken off a plate
- `placard/proof.py` -- bench proofs of a single plate
- `placard/run.py` -- reports over a whole press run

Run the tests with:

    python3 -m unittest discover -t . -s tests
