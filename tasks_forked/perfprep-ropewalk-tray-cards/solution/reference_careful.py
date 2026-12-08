from pathlib import Path

Path("ropewalk/blend.py").write_text(
    '''from ropewalk.errors import UnknownMark


def card_trays(plan, trays):
    """Build a blend card for each sample tray."""
    compiled = plan._register
    by_mark = compiled.by_mark
    cards = []
    for tray in trays:
        card = {}
        for mark, weight in tray.items():
            try:
                spindle = by_mark[mark]
            except KeyError:
                raise UnknownMark(mark)
            key = spindle.strand.key
            card[key] = card.get(key, 0.0) + float(weight)
        cards.append(card)
    return cards
'''
)
