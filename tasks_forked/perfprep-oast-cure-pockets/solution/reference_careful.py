from pathlib import Path

path = Path("oasting/samples.py")
text = path.read_text()
if "def cure_pockets(" in text:
    raise SystemExit("cure_pockets already present")
old = "from oasting.kiln import kindle_kiln\n"
new = "from oasting.kiln import kindle_kiln, kiln_for\n"
if old not in text:
    raise SystemExit("expected import not found")
text = text.replace(old, new, 1)
text += """


def cure_pockets(pockets, floor_id):
    kiln = kiln_for(floor_id)
    readings = []
    for pocket in pockets:
        reading = kiln.draw(pocket)
        readings.append(reading)
    return readings
"""
path.write_text(text)
