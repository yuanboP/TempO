from pathlib import Path

PATH = Path("dyehouse/kitchen.py")
STUB = '''def write_strike_cards(house_id: str, lots: list[Lot]) -> list[StrikeCard]:
    """Issue a strike card for every lot in the list, in list order."""
    raise NotImplementedError("write_strike_cards")
'''
BODY = '''def write_strike_cards(house_id: str, lots: list[Lot]) -> list[StrikeCard]:
    """Issue a strike card for every lot in the list, in list order."""
    return [strike_card_for(lot, recipe_for(house_id, lot)) for lot in lots]
'''
src = PATH.read_text()
if STUB not in src:
    raise SystemExit("write_strike_cards stub not found")
PATH.write_text(src.replace(STUB, BODY, 1))
