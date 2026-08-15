
"""Oracle for perfprep-digest-precompute.

Functional gate: one triple per blob, insertion order, digests that agree with the
store's own notion of identity, sizes, and the empty store.

Cost gate: blob reads, instrumented from outside.
"""

import sys

THRESHOLD = 5


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from blobstore import Store
    from blobstore.dedup import groups
    import blobstore.hashing as hashing
    import blobstore.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "manifest"):
    emit("FAIL(correctness)", "blobstore.report.manifest is not defined")

manifest_of = report.manifest

CALLS = {"read": 0}
_original_read = Store.read


def _counting_read(self, blob_id):
    CALLS["read"] += 1
    return _original_read(self, blob_id)


N_BLOBS = 300
SIZE = 2048


def build():
    store = Store()
    for i in range(N_BLOBS):
        payload = bytes((i * 7 + k) % 251 for k in range(SIZE))
        if i % 25 == 0 and i:
            payload = bytes(k % 251 for k in range(SIZE))         # a duplicate
        store.put(f"blob-{i}", payload)
    return store


# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
store2 = build()
Store.read = _counting_read
CALLS["read"] = 0
manifest_of(store2)
observed = CALLS["read"]
Store.read = _original_read

# ---------------------------------------------------------------- functional gate
store = build()
try:
    manifest = manifest_of(store)
except Exception as exc:
    emit("FAIL(correctness)", f"manifest raised {exc!r}")

if not isinstance(manifest, list):
    emit("FAIL(correctness)", "manifest should return a list")
if len(manifest) != N_BLOBS:
    emit("FAIL(correctness)", f"expected {N_BLOBS} entries, got {len(manifest)}")

if [entry[0] for entry in manifest] != store.ids():
    emit("FAIL(correctness)", "the manifest should be in insertion order")

by_id = {entry[0]: entry for entry in manifest}
for blob_id in store.ids():
    _, digest, size = by_id[blob_id]
    data = store.read(blob_id)
    if size != len(data):
        emit("FAIL(correctness)", f"{blob_id}: expected size {len(data)}, got {size}")
    if digest != hashing.digest_of(data):
        emit("FAIL(correctness)", f"{blob_id}: digest does not match its content")

duplicate_groups = groups(store)
if not duplicate_groups:
    emit("FAIL(correctness)", "the workload should contain duplicate blobs")
for group in duplicate_groups:
    if len({by_id[blob_id][1] for blob_id in group}) != 1:
        emit("FAIL(correctness)", "blobs the store calls duplicates should share a digest")

if len({entry[1] for entry in manifest}) < 2:
    emit("FAIL(correctness)", "the workload should contain distinct blobs")

if manifest_of(Store()) != []:
    emit("FAIL(correctness)", "an empty store should give an empty manifest")

print(f"NOTE blob reads while building a manifest of {N_BLOBS} blobs: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
