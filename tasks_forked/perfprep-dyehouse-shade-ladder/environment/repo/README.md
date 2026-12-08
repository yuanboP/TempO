# dyehouse

Process control for a commission dyehouse: a recipe book, a vat floor, the
baths standing on it, and the run-sheet planning the shift supervisor works
from.

    from tests.fixtures import build_plant
    plant = build_plant()
    plant.dye_lot("navy", "JET-1", 180.0)

Run the tests with:

    python3 -m unittest discover -s tests -t .
