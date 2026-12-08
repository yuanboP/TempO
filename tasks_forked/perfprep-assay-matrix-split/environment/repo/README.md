# assaylab

Bench tooling for a small wet-chemistry lab.

* `assaylab/taxonomy.py` — the matrix rule table
* `assaylab/keying.py` — factorised matrix labels for a run of descriptors
* `assaylab/sheet.py` — a rack of samples read against a taxonomy
* `assaylab/batching.py` — instrument batches
* `assaylab/intake.py` — the booking-in desk
* `assaylab/report.py` — paperwork

Run the suite from the repository root:

    python3 -m unittest discover -s tests -t .
