from pathlib import Path

Path("rangebook/cards.py").write_text(
    '''"""Cut-card layout for a recorded brand."""

from rangebook.book import seal_of


def absent_card(code):
    return {"code": code, "present": False}


def card_for(record, code):
    if record is None:
        return absent_card(code)
    return {
        "code": code,
        "present": True,
        "iron": record["iron"],
        "position": record["position"],
        "earmarks": [dict(m) for m in record["earmarks"]],
        "owner": record["owner"],
        "ranch": record["ranch"],
    }


def cut_cards(book, codes):
    seal_of(book)
    roll = book._roll
    cards = []
    for code in codes:
        record = roll.get(code)
        cards.append(card_for(record, code))
    return cards
'''
)
