import io, os, re

PATH = os.path.join("dyehouse", "blending.py")
SRC = io.open(PATH, encoding="utf-8").read()

ADDITION = '''

def blend_series(recipe, loads):
    """Read `recipe` back at each load in `loads`, in the order given."""
    return [preview_reading(recipe, load) for load in loads]
'''

SRC = re.sub(r"\n+\Z", "\n", SRC) + ADDITION
io.open(PATH, "w", encoding="utf-8").write(SRC)
print("patched", PATH)
