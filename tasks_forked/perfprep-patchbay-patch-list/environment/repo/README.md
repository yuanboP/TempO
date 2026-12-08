# patchbay

Model a modular rack and the cables strung across it.

    from patchbay import Cable, jack_table, signal_faults
    from patchbay.report import inventory

Modules sit in numbered slots and carry jacks; every jack answers to a label.
Racks are immutable -- `with_module` and `without_slot` hand back a new rack
with a bumped revision.

Run the tests with:

    python -m unittest discover -s tests -t .
