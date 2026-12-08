from pathlib import Path

Path("oast/walk.py").write_text(
    '''from oast.desk import sketch_card


def cards_for_cure(slip_text, stations):
    cards = []
    for station in stations:
        cards.append(sketch_card(slip_text, station))
    return cards
'''
)
