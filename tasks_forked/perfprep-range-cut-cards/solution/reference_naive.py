from pathlib import Path

Path("rangebook/cards.py").write_text(
    '''"""Cut-card layout for a recorded brand."""

from rangebook.clerk import brand_in_book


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
    return [card_for(brand_in_book(book, code), code) for code in codes]
'''
)
