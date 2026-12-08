from pathlib import Path

IMPORT = "from clewloft.geom import measure_panel\n"
NEW = '''
def cutting_tickets(suit):
    lofting = loft(suit)
    tickets = []
    for index, panel in enumerate(suit.panels()):
        cut = lofting.cut(index)
        measured = measure_panel(panel, suit.cloth, suit.seam_mm, suit.tabling_mm)
        tickets.append(
            {
                "name": cut.name,
                "luff_mm": cut.luff_mm,
                "leech_mm": cut.leech_mm,
                "foot_mm": cut.foot_mm,
                "cloth_run_mm": measured.run_mm,
                "weight_g": measured.weight_g,
                "cloth": lofting.cloth.id,
            }
        )
    return tickets
'''

path = Path("clewloft/yard.py")
text = path.read_text()
needle = "def cutting_tickets("
if needle in text:
    text = text[: text.index(needle)]
if "measure_panel" not in text:
    text = text.replace(
        "from clewloft.lofting import loft, loft_panel, ticket_from_lofting\n",
        "from clewloft.lofting import loft, loft_panel, ticket_from_lofting\n" + IMPORT,
        1,
    )
path.write_text(text.rstrip() + "\n\n" + NEW.lstrip())
print("applied careful")
