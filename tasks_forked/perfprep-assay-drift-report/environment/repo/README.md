# assay

Bench-top absorbance assay toolkit.

- `assay/calibration.py` - optical windows and the coefficient table
- `assay/bank.py` - lamps, warmed channels, sessions
- `assay/probe.py` - readings for a specimen held on its own
- `assay/reports.py` - per-batch tables
- `assay/bench.py` - operator helpers for the specimen on the bench

Run the tests with `python3 -m unittest discover -s tests -t .`.
