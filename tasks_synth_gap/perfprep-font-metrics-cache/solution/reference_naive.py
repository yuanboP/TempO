"""Reference edit: table sizer that measures each cell with width_of."""

PATH = "quire/table.py"

IMPORT = "from quire.metrics import width_of\n"

FUNC = (
    "\n\ndef measure_columns(rows, font, size):\n"
    '    """Return the width of the widest cell in each column, in points."""\n'
    "    if not rows:\n"
    "        return []\n"
    "    n_cols = len(rows[0])\n"
    "    for row in rows:\n"
    "        if len(row) != n_cols:\n"
    '            raise ValueError("rows have unequal lengths")\n'
    "    return [max(width_of(row[i], font, size) for row in rows) for i in range(n_cols)]\n"
)

with open(PATH) as handle:
    source = handle.read()

marker = '"""Table drawing operators."""\n'
source = source.replace(marker, marker + "\n" + IMPORT, 1)

with open(PATH, "w") as handle:
    handle.write(source + FUNC)

print("added measure_columns (width_of per cell) to %s" % PATH)
