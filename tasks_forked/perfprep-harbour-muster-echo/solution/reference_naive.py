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
        from lockbook.marks import echo_passages

        return echo_passages(self._passages, self._key, field, op)
"""
if needle not in src:
    raise SystemExit("cannot patch muster.py")
path.write_text(src.replace(needle, needle + addition, 1))
