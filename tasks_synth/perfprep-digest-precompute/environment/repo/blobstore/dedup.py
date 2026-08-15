
"""Finding blobs that hold the same content."""


def groups(store):
    """Groups of blob ids whose catalog keys agree."""
    catalog = store.catalog()
    buckets = {}
    for blob_id in store.ids():
        buckets.setdefault(catalog[blob_id]["key"], []).append(blob_id)
    return [ids for ids in buckets.values() if len(ids) > 1]
