# vault

A small records vault. Leaves are stored in bundles; a bundle folds into a
`seal` that receipts and audit reports quote.

    from vault.fixtures import sample_store
    from vault import describe_bundle

    store = sample_store()
    describe_bundle(store, "bnd-alder")

Modules:

- `vault.records`  - `Leaf` and `Bundle` value types
- `vault.store`    - `Store`, `build_store`
- `vault.sealing`  - payload folding
- `vault.manifest` - `Manifest`, the sealed view of one bundle
- `vault.probe`    - single-shot lookups (`seal_for`, `verify_receipt`)
- `vault.audit`    - reconciliation reports
- `vault.custody`  - custodian-facing views
- `vault.fixtures` - sample and synthetic contents

Run the tests with:

    python3 -m unittest discover -s tests -t .
