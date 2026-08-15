"""Reference edit: table sizer that loads the metrics once."""

PATH = "quire/table.py"

IMPORT = "from quire.metrics import load_metrics\n"

FUNC = (
    "\n\ndef measure_columns(rows, font, size):\n"
    '    """Return the width of the widest cell in each column, in points."""\n'
    "    if not rows:\n"
    "        return []\n"
    "    n_cols = len(rows[0])\n"
    "    for row in rows:\n"
    "        if len(row) != n_cols:\n"
    '            raise ValueError("rows have unequal lengths")\n'
    "    metrics = load_metrics(font)\n"
    "    return [max(metrics.advance(row[i], size) for row in rows) for i in range(n_cols)]\n"
)

with open(PATH) as handle:
    source = handle.read()

marker = '"""Table drawing operators."""\n'
source = source.replace(marker, marker + "\n" + IMPORT, 1)

with open(PATH, "w") as handle:
    handle.write(source + FUNC)

print("added measure_columns (single metrics load) to %s" % PATH)
