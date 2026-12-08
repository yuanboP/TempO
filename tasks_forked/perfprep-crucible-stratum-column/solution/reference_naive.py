"""Apply the naive (correct, costlier) reference implementation."""

import io

ADDITION = '''

def stratum_column(batch, spec):
    """The stratum label of every specimen, in batch order."""
    return tuple(
        batch.grouped(spec).label_at(position) for position in range(len(batch))
    )
'''

path = "crucible/report.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def stratum_column(" in source:
    raise SystemExit("stratum_column already present in %s" % path)

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("naive: patched %s" % path)
