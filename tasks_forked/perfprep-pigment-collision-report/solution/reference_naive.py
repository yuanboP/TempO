import os

PATH = os.path.join("pigment", "intake.py")

ADDITION = """

def collision_report(book, batch):
    \"\"\"Pairs of (batch code, earliest book code) reading as the same shade.\"\"\"
    report = []
    for incoming in batch:
        for entry in book:
            if matches(entry, incoming):
                report.append((incoming.code, entry.code))
                break
    return report
"""

with open(PATH) as handle:
    source = handle.read()

if "def collision_report" not in source:
    source = source.rstrip() + "\n\n" + ADDITION.lstrip("\n")

with open(PATH, "w") as handle:
    handle.write(source)

print("applied naive reference to " + PATH)
