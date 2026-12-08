"""Sample and synthetic vault contents."""

from .store import build_store

CUSTODIANS = ("wren", "hollis", "marek", "oyelaran", "tsuda", "bergstrom")

SAMPLE = [
    {
        "bundle": "bnd-alder",
        "label": "Alder intake",
        "leaves": [
            ("lf-a1", "wren", "deed of transfer, parcel 4", 1710),
            ("lf-a2", "wren", "survey annex, parcel 4", 1711),
            ("lf-a3", "hollis", "notarised addendum", 1719),
        ],
    },
    {
        "bundle": "bnd-birch",
        "label": "Birch intake",
        "leaves": [
            ("lf-b1", "marek", "lease, unit 12", 1720),
            ("lf-b2", "marek", "lease rider, unit 12", 1722),
        ],
    },
    {
        "bundle": "bnd-cedar",
        "label": "Cedar intake",
        "leaves": [
            ("lf-c1", "tsuda", "bill of lading 88-A", 1731),
            ("lf-c2", "bergstrom", "customs release 88-A", 1733),
            ("lf-c3", "bergstrom", "inspection note 88-A", 1734),
            ("lf-c4", "hollis", "storage receipt 88-A", 1740),
        ],
    },
]


def sample_store():
    return build_store(SAMPLE)


def synthetic_spec(bundles=6, per_bundle=20, body_bytes=180):
    """Deterministic filler contents for larger runs."""
    spec = []
    tick = 4000
    for b in range(bundles):
        name = "bnd-%02d" % b
        leaves = []
        for i in range(per_bundle):
            leaf_id = "lf-%02d-%03d" % (b, i)
            custodian = CUSTODIANS[(b * 7 + i) % len(CUSTODIANS)]
            filler = ("%s|%d|" % (leaf_id, b * 31 + i)) * 40
            leaves.append((leaf_id, custodian, filler[:body_bytes], tick))
            tick += 3
        spec.append({"bundle": name, "label": "Synthetic %02d" % b, "leaves": leaves})
    return spec


def synthetic_store(bundles=6, per_bundle=20, body_bytes=180):
    return build_store(synthetic_spec(bundles, per_bundle, body_bytes))
