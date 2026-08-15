Add a manifest to the store reports.

`blobstore.report` can already describe one blob, label it, show its first bytes and
say whether it is empty. Add a function

    manifest(store)

which returns a list of `(blob_id, digest, size)` triples, one per stored blob, in
insertion order.

Each triple must be what `entry` reports for that blob. An empty store gives an
empty list.

Keep the existing functions unchanged and the existing test suite passing.
