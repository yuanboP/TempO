Add a manifest to the store reports.

`blobstore.report` can already label a blob, show its first bytes and say whether it
is empty. Add a function

    manifest(store)

which returns a list of `(blob_id, digest, size)` triples, one per stored blob, in
insertion order.

The digest of a blob is the hex digest of its bytes, so two blobs holding identical
content carry the same digest. The size is how many bytes the blob holds. An empty
store gives an empty list.

Keep the existing functions unchanged and the existing test suite passing.
