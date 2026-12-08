from pathlib import Path

path = Path("lockbook/muster.py")
src = path.read_text()
if "    def echo(" in src:
    raise SystemExit("already patched")
needle = """    def count(self):
        tallies = [0] * len(self._legend)
        for slot in self._slots:
            tallies[slot] += 1
        return dict(zip(self._legend, tallies))
"""
addition = """
    def echo(self, field, op="total"):
        if op not in ("total", "peak"):
            raise ValueError(op)
        values = self._values(field)
        pooled = reduce_slots(self._slots, self._legend, values, op)
        painted = []
        for slot in self._slots:
            painted.append(pooled[slot])
        return painted
"""
if needle not in src:
    raise SystemExit("cannot patch muster.py")
path.write_text(src.replace(needle, needle + addition, 1))
