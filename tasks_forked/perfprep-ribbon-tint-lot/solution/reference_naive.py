"""Apply the correct-but-costly ribbon entry."""
from pathlib import Path

path = Path("dyehouse/vats.py")
src = path.read_text()
if "def tint_ribbon(" in src:
    raise SystemExit(0)
path.write_text(
    src
    + """


def tint_ribbon(liquor, fibre, metres):
    return raise_vat(liquor).tint(fibre, metres)
"""
)
