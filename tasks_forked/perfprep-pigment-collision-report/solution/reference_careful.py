import os

PATH = os.path.join("pigment", "intake.py")

ADDITION = """

def collision_report(book, batch):
    \"\"\"Pairs of (batch code, earliest book code) reading as the same shade.\"\"\"
    book_table = signature_table(book)
    first_holder = {}
    for entry in book:
        first_holder.setdefault(book_table[entry.code], entry.code)
    batch_table = signature_table(batch)
    report = []
    for incoming in batch:
        holder = first_holder.get(batch_table[incoming.code])
        if holder is not None:
            report.append((incoming.code, holder))
    return report
"""

with open(PATH) as handle:
    source = handle.read()

if "def collision_report" not in source:
    source = source.rstrip() + "\n\n" + ADDITION.lstrip("\n")

with open(PATH, "w") as handle:
    handle.write(source)

print("applied careful reference to " + PATH)
