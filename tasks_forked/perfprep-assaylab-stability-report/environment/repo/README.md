# assaylab

A small materials-testing lab.

* `catalog` -- profiles and specimen records
* `hardware` -- benches, calibration, the pool of live benches
* `readings` -- corrected values and deviations
* `panels` -- panel runs over a specimen list
* `audit` -- rechecks of flagged specimens
* `intake` -- the arrivals counter
* `reports` -- reports assembled from a specimen set

Run the tests with `python3 -m unittest discover -s tests -t .`.
