from pathlib import Path

TARGET = Path("underwood/sale.py")
MARKER = "def cant_counts(sale):"
INSERT = '''def coupes_by_cant(sale):
    from underwood.marks import cant_name

    grouped = {}
    for coupe in sale.coupes:
        cant = cant_name(coupe, sale.roll)
        grouped.setdefault(cant, []).append(coupe.tag)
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
