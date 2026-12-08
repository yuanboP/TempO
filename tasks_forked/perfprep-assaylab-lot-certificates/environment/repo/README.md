# assaylab

Bench-top assay orchestration for the reference lab.

    from assaylab import Bench, LabConfig, MethodLimits, Sample, run_panel

    config = LabConfig(limits={"uv": MethodLimits(0.0, 0.9)})
    bench = Bench(config)
    run_panel(bench, [Sample("A1", "uv", 0.31)])

Panels take a bench. `assay(config, sample)` is there for callers that hold no bench
of their own.

Run the tests with:

    python3 -m unittest discover -t . -s tests -v
