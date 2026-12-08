# vaultworks

Retrieval and paperwork for the county record vault.

    python -m vaultworks.cli lookup NA-004
    python -m vaultworks.cli report T-14
    python -m vaultworks.cli note T-14

Run the tests with `python -m unittest discover -s tests -t .`.

Layout:

* `vaultworks/catalog.py` -- the accession register and the box lists
* `vaultworks/readers.py` -- shelf readers and the pool that holds them
* `vaultworks/workspace.py` -- reading desks
* `vaultworks/drafting.py` -- the paperwork drafted for a box
* `vaultworks/cli.py` -- counter clerk commands
