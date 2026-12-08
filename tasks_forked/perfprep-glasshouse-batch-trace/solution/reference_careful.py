import io

PATH = "glasshouse/preview.py"
BODY = '''

def trace(book, readings):
    """Which rules select each reading, in registration order."""
    rows = []
    for reading in readings:
        tags = normalise_tags(reading.tags)
        hits = []
        for rule in book.rules:
            if book.matcher_for(rule.id).test(tags):
                hits.append(rule.id)
        rows.append({"reading": reading.id, "rules": hits})
    return rows
'''

src = io.open(PATH, encoding="utf-8").read()
src = src.replace(
    "from .rules import matches\n",
    "from .rules import matches\nfrom .selectors import normalise_tags\n",
    1,
)
if not src.endswith("\n"):
    src += "\n"
src += BODY
io.open(PATH, "w", encoding="utf-8").write(src)
print("applied careful ->", PATH)
