METHOD = """\
    def assess_text(self, source, shipment):
        key = "text:" + grammar.fingerprint(source)
        program = self._acquire(key, source)
        return program.apply(shipment)

"""

import io, os, sys

PATH = os.path.join("tariff", "engine.py")
ANCHOR = "    def known(self):"

with io.open(PATH, encoding="utf-8") as handle:
    src = handle.read()

if "def assess_text" in src:
    sys.exit("assess_text already present")
if ANCHOR not in src:
    sys.exit("anchor missing from %s" % PATH)

src = src.replace(ANCHOR, METHOD + ANCHOR, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(src)
print("patched %s" % PATH)
