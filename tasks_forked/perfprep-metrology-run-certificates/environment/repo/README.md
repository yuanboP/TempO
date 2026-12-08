# caliper

Calibration bookkeeping for a metrology bench.

* `caliper.specstore` -- the published specification fragments.
* `caliper.profiles` -- settles fragments into a `Profile` for a model.
* `caliper.verification` -- verdicts for a run of readings.
* `caliper.reports` -- drift and coverage summaries.
* `caliper.certificates` -- customer-facing certificates.

Run the tests with `python3 -m unittest discover -s tests -t .`.
