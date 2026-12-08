# pressroom

Imposition helpers for a sheetfed pressroom.

    from pressroom.jobs import build_job
    from pressroom.reports import sheet_manifest

    job = build_job("T-1", [("S000", "quarto", [(0, 0), (2, 3)], 1)])
    sheet_manifest(job)

Run the tests with:

    python3 -m unittest discover -s tests -t . -q
