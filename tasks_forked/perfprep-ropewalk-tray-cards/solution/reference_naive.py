from pathlib import Path

Path("ropewalk/blend.py").write_text(
    '''from ropewalk.lookup import spindle_named


def card_trays(plan, trays):
    """Build a blend card for each sample tray."""
    cards = []
    for tray in trays:
        card = {}
        for mark, weight in tray.items():
            spindle = spindle_named(plan, mark)
            key = spindle.strand.key
            card[key] = card.get(key, 0.0) + float(weight)
        cards.append(card)
    return cards
'''
)
