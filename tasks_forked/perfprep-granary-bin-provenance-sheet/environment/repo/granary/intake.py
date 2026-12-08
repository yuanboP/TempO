from .model import Lot


def tip(store, bin_id, lot_id, grower, moisture, kilos):
    lot = Lot(lot_id=lot_id, grower=grower, moisture=moisture, kilos=kilos)
    store.deposit(bin_id, lot)
    return lot


def intake_ticket(store, bin_id, lot):
    return {
        "bin": bin_id,
        "lot": lot.lot_id,
        "grower": lot.grower,
        "moisture": lot.moisture,
        "kilos": lot.kilos,
        "seal": store.seals.seal_for(bin_id),
    }


def day_book(store, bin_id, lots):
    ticket = None
    for lot in lots:
        store.deposit(bin_id, lot)
        ticket = intake_ticket(store, bin_id, lot)
    return ticket
