# crucible

Stratification for a metallurgical assay bench.

A `Batch` is an ordered docket of `Specimen` records. A `StratumSpec` names the
axes -- alloy family, mass band, shift window, furnace -- along which a docket
is cut. `batch.grouped(spec)` returns a `GroupedBatch` exposing `codes`,
`levels`, `label_at` and `partitions`; the reports in `crucible.report` are all
built on it.

    from crucible.fixtures import demo_batch
    from crucible.report import stratum_tally
    from crucible.rules import StratumSpec

    stratum_tally(demo_batch(200), StratumSpec(("family", "band")))

Run the tests with `python3 -m unittest discover -s tests`.
