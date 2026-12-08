# sortline

Chute assignment and wave reporting for a parcel sortation depot.

- `sortline.rules` -- the prefix rule chain and the chute evaluator.
- `sortline.routing` -- placing one parcel, or factorising a whole wave.
- `sortline.consignment` -- a wave of parcels plus the chain in force.
- `sortline.reports` -- the shift supervisor's wave summaries.
- `sortline.intake` -- the arrivals desk, before a wave is formed.

Run the tests with `python3 -m unittest discover -s tests -t .`
