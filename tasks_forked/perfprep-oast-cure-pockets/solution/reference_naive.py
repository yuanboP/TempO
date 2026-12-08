from pathlib import Path

path = Path("oasting/samples.py")
text = path.read_text()
if "def cure_pockets(" in text:
    raise SystemExit("cure_pockets already present")
path.write_text(
    text
    + """


def cure_pockets(pockets, floor_id):
    return [dry_sample(pocket, floor_id) for pocket in pockets]
"""
)
