"""Reference implementation (careful). Run with python3 from the repo root."""

import io
import os

BODY = '''

def dye_lot(skeins, recipe, litres=vats.DEFAULT_LITRES, on_fault="raise"):
    """Dye every skein in the lot to one recipe, in order."""
    if on_fault not in ("raise", "skip"):
        raise ValueError("on_fault must be 'raise' or 'skip', not %r" % (on_fault,))
    house = Dyehouse(litres)
    try:
        bath = house.bath(recipe)
        dyed = []
        for skein in skeins:
            try:
                dyed.append(bath.immerse(skein))
            except FibreFault:
                if on_fault == "raise":
                    raise
                dyed.append(None)
        return dyed
    finally:
        house.retire()
'''

IMPORT_OLD = "from . import vats\nfrom .bench import Dyehouse\n"
IMPORT_NEW = "from . import vats\nfrom .bench import Dyehouse\nfrom .errors import FibreFault\n"


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def main():
    runs_path = os.path.join("dyehouse", "runs.py")
    src = read(runs_path)
    if IMPORT_OLD in src:
        src = src.replace(IMPORT_OLD, IMPORT_NEW, 1)
    write(runs_path, src.rstrip("\n") + "\n" + BODY)

    init_path = os.path.join("dyehouse", "__init__.py")
    init = read(init_path)
    init = init.replace(
        "from .runs import dye_skein,",
        "from .runs import dye_lot, dye_skein,",
        1,
    )
    init = init.replace('    "dye_skein",', '    "dye_lot",\n    "dye_skein",', 1)
    write(init_path, init)


if __name__ == "__main__":
    main()
