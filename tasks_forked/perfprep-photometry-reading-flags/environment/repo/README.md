# bench

Response curves and reading verdicts for a photometry bench.

    from bench import Run
    from bench.profiles import profile_named

    run = Run(profile_named("head-a"), [1200.0, 1450.5, 980.0])
    print(run.levels())
    print(run.span())

Run the tests with:

    python3 -m unittest discover -s tests -t .
