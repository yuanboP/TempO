def bin_manifest(store, bin_id):
    bin_ = store.bin(bin_id)
    return {
        "bin": bin_.bin_id,
        "silo": bin_.silo,
        "grade": bin_.grade,
        "lots": len(bin_.lots),
        "kilos": bin_.kilos(),
        "seal": store.seals.seal_for(bin_id),
    }


def silo_manifest(store, silo):
    return [
        bin_manifest(store, bin_id)
        for bin_id in store.bin_ids()
        if store.bin(bin_id).silo == silo
    ]


def grade_summary(store, grade):
    rows = []
    for bin_id in store.bin_ids():
        bin_ = store.bin(bin_id)
        if bin_.grade != grade:
            continue
        rows.append(
            {
                "bin": bin_id,
                "kilos": bin_.kilos(),
                "seal": store.seals.seal_for(bin_id),
            }
        )
    return rows
