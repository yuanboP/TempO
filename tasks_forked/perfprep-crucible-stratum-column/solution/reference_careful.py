"""Apply the careful reference implementation of stratum_column."""

import io

ADDITION = '''

def stratum_column(batch, spec):
    """The stratum label of every specimen, in batch order."""
    grouped = batch.grouped(spec)
    names = grouped.level_names()
    return tuple(names[code] for code in grouped.codes)
'''

path = "crucible/report.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def stratum_column(" in source:
    raise SystemExit("stratum_column already present in %s" % path)

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("careful: patched %s" % path)
