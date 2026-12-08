#!/usr/bin/env python3
"""Apply the careful reference implementation of custody_ledger."""
import io
import os

ADDITION = """

def custody_ledger(store, leaf_ids):
    \"\"\"Sealed custody rows for an arbitrary run of leaf ids.\"\"\"
    wanted = []
    seen = set()
    for leaf_id in leaf_ids:
        if leaf_id in seen:
            continue
        seen.add(leaf_id)
        wanted.append(store.leaf(leaf_id))

    grouped = {}
    for rec in wanted:
        grouped.setdefault(rec.bundle_id, []).append(rec)

    rows = []
    for bundle_id in sorted(grouped):
        manifest = Manifest.for_bundle(store, bundle_id)
        seal = manifest.seal
        places = {}
        for index, entry in enumerate(manifest.entries(), start=1):
            places[entry.leaf_id] = index
        for rec in grouped[bundle_id]:
            rows.append(
                {
                    "leaf": rec.leaf_id,
                    "bundle": rec.bundle_id,
                    "custodian": rec.custodian,
                    "seal": seal,
                    "position": places[rec.leaf_id],
                }
            )

    rows.sort(key=lambda row: (row["bundle"], row["position"]))
    return rows
"""


def patch_custody(path):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    if "def custody_ledger(" in text:
        raise SystemExit("custody_ledger already present")
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n" + ADDITION)


def patch_init(path):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    text = text.replace(
        "from .custody import custodian_of, custodian_receipt, transfer_log, holders",
        "from .custody import (\n"
        "    custodian_of,\n"
        "    custodian_receipt,\n"
        "    custody_ledger,\n"
        "    transfer_log,\n"
        "    holders,\n"
        ")",
    )
    text = text.replace(
        '    "custodian_receipt",',
        '    "custodian_receipt",\n    "custody_ledger",',
    )
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    root = os.getcwd()
    patch_custody(os.path.join(root, "vault", "custody.py"))
    patch_init(os.path.join(root, "vault", "__init__.py"))
    print("careful reference applied")
