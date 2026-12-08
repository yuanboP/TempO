# assaylab

Bench-side screening for reagent assay panels.

    from assaylab import Bench, Sample, run_panel

    bench = Bench()
    readings = run_panel(bench, [Sample("A1", "lipid", 3.0)])

Run the tests with:

    python3 -m unittest discover
