from pathlib import Path

path = Path("sailloft/ops.py")
src = path.read_text()
old = '''def preview_guest_card(desk: LoftDesk, house_card: str, guest_spec: dict, panels: list[Panel]):
    raise NotImplementedError("preview_guest_card")
'''
new = '''def preview_guest_card(desk: LoftDesk, house_card: str, guest_spec: dict, panels: list[Panel]):
    return [
        panel.tag
        for panel in panels
        if desk.grade(house_card, panel)["mark"] != score_against_spec(guest_spec, panel)["mark"]
    ]
'''
if old not in src:
    raise SystemExit("stub not found")
path.write_text(src.replace(old, new, 1))
