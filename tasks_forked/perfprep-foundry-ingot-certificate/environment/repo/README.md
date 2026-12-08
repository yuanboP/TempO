# ravensgate

Shop-floor tooling for the Ravensgate iron yard.

    foundry/bench.py       the optical emission bench in the assay room
    foundry/alloys.py      composition arithmetic
    foundry/tolerances.py  trace element ceilings per grade
    foundry/heats.py       heats, ingots, and single-ingot profiles
    foundry/certs.py       shipment paperwork
    foundry/roster.py      stock heats kept on file

Run the tests from the repository root:

    python3 -m unittest discover -s tests -t .
