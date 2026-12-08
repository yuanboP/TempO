# bindery

Collation and paperwork for a hand bindery.

A `Volume` is an ordered run of `Gathering` objects, each holding `Leaf` objects.
Folio numbers run from 1 across the whole volume, so they are produced by
`collation.fold_folios`. A `Press` is the bench a binder works at; paperwork in
`reports` is written against a press, one-off reader questions in `terminal` are
answered through `lookup`.

Run the tests with:

    python3 -m unittest discover -s tests -t .
