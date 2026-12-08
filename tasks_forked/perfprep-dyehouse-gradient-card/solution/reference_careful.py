import io, os, re

PATH = os.path.join("dyehouse", "blending.py")
SRC = io.open(PATH, encoding="utf-8").read()

ADDITION = '''

def blend_series(recipe, loads):
    """Read `recipe` back at each load in `loads`, in the order given."""
    card = []
    with RACK.borrow() as vessel:
        for load in loads:
            vessel.reset()
            _charge(vessel, recipe, load)
            card.append(_draw(vessel))
    return card
'''

SRC = re.sub(r"\n+\Z", "\n", SRC) + ADDITION
io.open(PATH, "w", encoding="utf-8").write(SRC)
print("patched", PATH)
