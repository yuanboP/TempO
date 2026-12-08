# germplasm

Working set for a long-term seed vault.

- `germplasm/terminal.py` -- the link to the cold-store controller
- `germplasm/mirror.py` -- the local view filled from a controller snapshot
- `germplasm/util.py` -- shared shaping helpers
- `germplasm/reports.py` -- the standing reports curators run
- `germplasm/fixtures.py` -- a fixed demo vault

Run the tests with:

    python3 -m unittest discover -s tests -t .
