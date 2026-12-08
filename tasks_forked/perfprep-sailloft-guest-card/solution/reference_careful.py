from pathlib import Path

path = Path("sailloft/ops.py")
src = path.read_text()
old = '''from .cards import score_against_spec
from .cloth import Bolt, Panel
from .desk import LoftDesk
from .marks import empty_tally
'''
new = '''from .cards import raise_card, score_against_spec
from .cloth import Bolt, Panel
from .desk import LoftDesk
from .marks import empty_tally
'''
if old not in src:
    raise SystemExit("import block not found")
src = src.replace(old, new, 1)
old = '''def preview_guest_card(desk: LoftDesk, house_card: str, guest_spec: dict, panels: list[Panel]):
    raise NotImplementedError("preview_guest_card")
'''
new = '''def preview_guest_card(desk: LoftDesk, house_card: str, guest_spec: dict, panels: list[Panel]):
    house = desk.card(house_card)
    guest = raise_card(guest_spec)
    changed = []
    for panel in panels:
        house_mark = house.score(panel)["mark"]
        guest_mark = guest.score(panel)["mark"]
        if house_mark != guest_mark:
            changed.append(panel.tag)
    return changed
'''
if old not in src:
    raise SystemExit("stub not found")
path.write_text(src.replace(old, new, 1))
