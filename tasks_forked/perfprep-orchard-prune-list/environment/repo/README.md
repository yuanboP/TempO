# orchard

Canopy exposure modelling and fruit grading for a small orchard.

    python3 -m unittest discover -s . -p "test_*.py"

Modules

* `orchard.model` -- block, row and tree records
* `orchard.canopy` -- exposure geometry and block surveys
* `orchard.grading` -- yield bands, row ranking, thinning
* `orchard.inspector` -- single tree lookups for field staff
* `orchard.loader` -- the deterministic sample orchard
* `orchard.report` -- season reporting
