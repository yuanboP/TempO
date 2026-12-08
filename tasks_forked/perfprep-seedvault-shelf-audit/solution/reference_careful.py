import io
import os

TARGET = os.path.join("vaultgrid", "reports.py")

BODY = '\n\ndef shelf_audit(policy, accessions):\n    """Audit object for ``policy`` over ``accessions``."""\n    codes = list(accessions)\n    plan = shelves.ShelfPlan.from_policy(policy)\n    rows = []\n    unplaced = []\n    tally = {}\n    for accession in codes:\n        placement = plan.assign(accession)\n        if placement is None:\n            unplaced.append(accession)\n            continue\n        rows.append(\n            {\n                "accession": placement.accession,\n                "vault": placement.vault,\n                "rule": placement.rule,\n                "shelf": placement.shelf,\n            }\n        )\n        tally[placement.vault] = tally.get(placement.vault, 0) + 1\n    return {\n        "policy": policy.name,\n        "rows": rows,\n        "per_vault": {vault: tally[vault] for vault in sorted(tally)},\n        "unplaced": unplaced,\n    }\n'
IMPORT_OLD = "from . import shelves"
IMPORT_NEW = 'from . import shelves'

with io.open(TARGET, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def shelf_audit(" in text:
    raise SystemExit("shelf_audit already present in %s" % TARGET)

if IMPORT_NEW != IMPORT_OLD:
    text = text.replace(IMPORT_OLD, IMPORT_NEW, 1)

text = text.rstrip("\n") + "\n" + BODY.rstrip("\n") + "\n"

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied shelf_audit to %s" % TARGET)
