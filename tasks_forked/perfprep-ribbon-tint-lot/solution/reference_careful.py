"""Apply the standing-floor ribbon entry."""
from pathlib import Path

path = Path("dyehouse/vats.py")
src = path.read_text()
if "def tint_ribbon(" in src:
    raise SystemExit(0)
path.write_text(
    src
    + """


def tint_ribbon(liquor, fibre, metres):
    if metres <= 0:
        raise ValueError("metres must be positive")
    from dyehouse.house import common_yard

    yard = common_yard()
    vat = yard.floor.vat_for(liquor)
    lot = vat.tint(fibre, metres)
    return lot
"""
)
