from pathlib import Path

Path("oast/walk.py").write_text(
    '''from oast.intake import take_in


def cards_for_cure(slip_text, stations):
    intake = take_in(slip_text)
    cards = []
    for station in stations:
        cards.append(intake.card_at(station))
    return cards
'''
)
