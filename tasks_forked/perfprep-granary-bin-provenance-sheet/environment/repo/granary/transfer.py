class SealMismatch(Exception):
    pass


def transfer_receipt(store, bin_id, hauler):
    bin_ = store.bin(bin_id)
    return {
        "bin": bin_id,
        "hauler": hauler,
        "silo": bin_.silo,
        "kilos": bin_.kilos(),
        "seal": store.seals.seal_for(bin_id),
    }


def release_note(store, bin_ids, hauler):
    return [transfer_receipt(store, bin_id, hauler) for bin_id in bin_ids]


def accept_transfer(store, bin_id, declared_seal):
    seal = store.seals.seal_for(bin_id)
    if seal != declared_seal:
        raise SealMismatch("%s: declared %s, holds %s" % (bin_id, declared_seal, seal))
    return True
