#!/usr/bin/env python3
"""Apply the naive reference implementation of custody_ledger."""
import io
import os

ADDITION = """

def custody_ledger(store, leaf_ids):
    \"\"\"Sealed custody rows for an arbitrary run of leaf ids.\"\"\"
    rows = []
    seen = set()
    for leaf_id in leaf_ids:
        if leaf_id in seen:
            continue
        seen.add(leaf_id)
        rec = store.leaf(leaf_id)
        position = 1
        for index, entry in enumerate(store.leaves_in(rec.bundle_id), start=1):
            if entry.leaf_id == rec.leaf_id:
                position = index
                break
        rows.append(
            {
                "leaf": rec.leaf_id,
                "bundle": rec.bundle_id,
                "custodian": rec.custodian,
                "seal": seal_for(store, rec.bundle_id),
                "position": position,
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
    print("naive reference applied")
