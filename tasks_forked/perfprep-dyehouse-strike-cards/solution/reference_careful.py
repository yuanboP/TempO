from pathlib import Path

PATH = Path("dyehouse/kitchen.py")
STUB = '''def write_strike_cards(house_id: str, lots: list[Lot]) -> list[StrikeCard]:
    """Issue a strike card for every lot in the list, in list order."""
    raise NotImplementedError("write_strike_cards")
'''
BODY = '''def write_strike_cards(house_id: str, lots: list[Lot]) -> list[StrikeCard]:
    """Issue a strike card for every lot in the list, in list order."""
    folio = archive.pull_folio(house_id)
    cards: list[StrikeCard] = []
    for lot in lots:
        recipe = folio.recipe(lot.shade)
        cards.append(strike_card_for(lot, recipe))
    return cards
'''
src = PATH.read_text()
if STUB not in src:
    raise SystemExit("write_strike_cards stub not found")
PATH.write_text(src.replace(STUB, BODY, 1))
