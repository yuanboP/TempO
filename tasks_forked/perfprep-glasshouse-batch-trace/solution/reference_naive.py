import io

PATH = "glasshouse/preview.py"
BODY = '''

def trace(book, readings):
    """Which rules select each reading, in registration order."""
    rows = []
    for reading in readings:
        hits = []
        for rule in book.rules:
            if matches(rule.expr, reading.tags):
                hits.append(rule.id)
        rows.append({"reading": reading.id, "rules": hits})
    return rows
'''

src = io.open(PATH, encoding="utf-8").read()
if not src.endswith("\n"):
    src += "\n"
src += BODY
io.open(PATH, "w", encoding="utf-8").write(src)
print("applied naive ->", PATH)
