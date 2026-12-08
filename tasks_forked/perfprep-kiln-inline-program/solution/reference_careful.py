import io, os, sys

PATH = os.path.join("kilnworks", "controller.py")
ANCHOR = "    def peak_for(self, name: str) -> float:\n"
NEW = '''    def plan_inline(self, source: str) -> Plan:
        """The firing plan for a program supplied as text."""
        key = programs.source_key(source)
        return Plan.of(self._resolve(key, source))

'''

with io.open(PATH, encoding="utf-8") as fh:
    text = fh.read()

if "def plan_inline" in text:
    sys.exit(0)
if ANCHOR not in text:
    raise SystemExit("anchor not found in %s" % PATH)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(text.replace(ANCHOR, NEW + ANCHOR, 1))
