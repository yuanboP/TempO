
"""How much room the store is using."""


def stored(store):
    """How many bytes the packed blobs occupy."""
    return sum(store.packed_size(blob_id) for blob_id in store.ids())


def unpacked(store):
    """How many bytes the blobs come to once unpacked."""
    catalog = store.catalog()
    return sum(catalog[blob_id]["bytes"] for blob_id in store.ids())


def savings(store):
    """What packing is buying, as a fraction."""
    whole = unpacked(store)
    return 0.0 if not whole else 1.0 - stored(store) / whole
