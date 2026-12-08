# cartogram

Bookkeeping for surveyed parcel sheets.

A `Sheet` is one revision of a survey: an ordered run of `Parcel` records, each
with a tag, a band and a weight. Sheets are immutable; a new revision is a new
sheet. `cartogram.reconcile` compares two revisions, `cartogram.report` renders
summaries and `cartogram.audit` checks filed weights.

Run the tests with:

    python3 -m unittest discover -s tests -t .
