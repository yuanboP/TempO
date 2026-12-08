from pathlib import Path

TARGET = Path("underwood/sale.py")
MARKER = "def cant_counts(sale):"
INSERT = '''def coupes_by_cant(sale):
    grouped = {}
    labels = sale.slotting.labels
    codes = sale.slotting.codes
    for label in labels:
        grouped[label] = []
    n = len(sale.coupes)
    i = 0
    while i < n:
        code = codes[i]
        label = labels[code]
        grouped[label].append(sale.coupes[i].tag)
        i += 1
    return grouped


'''

text = TARGET.read_text()
if "def coupes_by_cant" in text:
    start = text.index("def coupes_by_cant")
    rest = text[start:]
    nxt = rest.find("\ndef ", 1)
    if nxt == -1:
        text = text[:start]
    else:
        text = text[:start] + rest[nxt + 1:]
if MARKER not in text:
    raise SystemExit("sale.py missing cant_counts")
text = text.replace(MARKER, INSERT + MARKER, 1)
TARGET.write_text(text)
