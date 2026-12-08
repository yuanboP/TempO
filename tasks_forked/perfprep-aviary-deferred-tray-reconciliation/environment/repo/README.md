# aviary

Ringing-office toolkit for a bird observatory.

The observatory logs *encounters* — a bird caught, ringed, re-trapped or
found — and lodges them with the national ringing registry.

* `aviary.schemes` — the scheme rules a record must satisfy.
* `aviary.link` — the registry link and its consignments.
* `aviary.station` — a station's record-filing surface.
* `aviary.desk` — the hut terminal, one record at a time.
* `aviary.intake` — bulk paths: season logs, recovery files, course sheets.
* `aviary.reports` — end-of-session summaries.

Run the tests with:

    python3 -m unittest discover -s tests -t .
