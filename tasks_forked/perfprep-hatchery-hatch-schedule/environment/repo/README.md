# hatchery

Incubation planning for a small poultry hatchery.

- `hatchery/store.py` -- the site specification sheet and its decoder
- `hatchery/profiles.py` -- breed profiles read out of that sheet
- `hatchery/trays.py` -- incubator trays and their spacing rules
- `hatchery/planner.py` -- assigns clutches to trays
- `hatchery/validate.py` -- pre-flight checks on one clutch
- `hatchery/report.py` -- views over a completed plan

Run the tests with:

    python3 -m unittest discover -s tests -t .
