# atelier

Pattern block grading for a made-to-measure workroom.

    from atelier import grading, markers

    grading.sheet_for("house/shirt")
    markers.plan_marker("house/jacket", ["48", "50"])

House blocks live in `atelier/catalogue.py` and are registered when the package
is imported. Blocks that arrive from outside go through
`grading.import_submission` or `markers.plan_submission`.

Run the tests with:

    python3 -m unittest discover -q -s tests -t .
