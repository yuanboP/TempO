import io
import os

PATH = os.path.join("loom", "report.py")

ADDITION = '''

def outline(draft):
    """Every block in the draft, one line each, parents before children."""
    table = span.SpanTable(draft.root)
    lines = []
    _outline_into(draft, draft.root, 0, table, lines)
    return lines


def _outline_into(draft, block, depth, table, lines):
    width = table.of(block)
    line = "%s%s %d/%d" % (
        "  " * depth,
        blocks.label(block),
        width,
        draft.width,
    )
    if width > draft.width:
        line += " !"
    lines.append(line)
    for child in blocks.children(block):
        _outline_into(draft, child, depth + 1, table, lines)
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if "def outline(" not in source:
    source = source.rstrip("\n") + "\n" + ADDITION

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched " + PATH)
