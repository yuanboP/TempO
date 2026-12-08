import io, os

PATH = os.path.join("granary", "provenance.py")

SOURCE = '''from .seal import seal_of_bin


def lot_stamp(store, bin_id, lot):
    bin_ = store.bin(bin_id)
    return {
        "lot": lot.lot_id,
        "grower": lot.grower,
        "silo": bin_.silo,
        "bin": bin_.bin_id,
        "kilos": lot.kilos,
        "seal": seal_of_bin(bin_),
    }


def find_lot(store, bin_id, lot_id):
    bin_ = store.bin(bin_id)
    for lot in bin_.lots:
        if lot.lot_id == lot_id:
            return lot_stamp(store, bin_id, lot)
    return None


def trace_lot(store, lot_id):
    for bin_id in store.bin_ids():
        stamp = find_lot(store, bin_id, lot_id)
        if stamp is not None:
            return stamp
    return None


def bin_sheet(store, bin_id, grower=None):
    bin_ = store.bin(bin_id)
    seal = store.seals.seal_for(bin_id)
    rows = []
    for lot in bin_.lots:
        if grower is not None and lot.grower != grower:
            continue
        rows.append(
            {
                "lot": lot.lot_id,
                "grower": lot.grower,
                "silo": bin_.silo,
                "bin": bin_.bin_id,
                "kilos": lot.kilos,
                "seal": seal,
            }
        )
    return rows
'''

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(SOURCE)
print("applied careful -> " + PATH)
