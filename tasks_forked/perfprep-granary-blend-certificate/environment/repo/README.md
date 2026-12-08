# granary

Bench-room assays for grain intake lots.

    from granary import synthetic_lot
    from granary.reports import lot_digest, digest_lines

    lot = synthetic_lot("IN-4471", 24)
    print("\n".join(digest_lines(lot_digest(lot, ["moisture", "protein"]))))

Layout:

* `granary/profiles.py` -- assay profiles and grading bands
* `granary/instruments.py` -- the optical bench
* `granary/bench.py` -- getting hold of a trimmed bench
* `granary/samples.py` -- lots and samples
* `granary/panels.py` -- one profile across a whole lot
* `granary/reports.py` -- what intake receives

Run the tests with `python3 -m unittest discover -s tests -t .`.
