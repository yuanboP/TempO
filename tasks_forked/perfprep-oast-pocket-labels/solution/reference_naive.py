from pathlib import Path

Path("oast/pockets.py").write_text(
    '''"""Cloth pocket labels sewn onto bagged hops leaving the oast."""

from oast.ledger import card_for


def stitch_label(lot_id, variety, alpha, oils, floor):
    return {
        "lot_id": lot_id,
        "variety": variety,
        "alpha": alpha,
        "oils": oils,
        "floor": floor,
    }


def pocket_labels(lots):
    labels = []
    for lot in lots:
        card = card_for(lot.variety)
        if card is None:
            continue
        labels.append(
            stitch_label(
                lot.lot_id,
                card.name,
                card.alpha,
                card.oils,
                card.floor,
            )
        )
    return labels
'''
)
