import io
import os

TARGET = os.path.join("pressroom", "marks.py")

ADDITION = '''

def overflow_marks(run):
    found = []
    for record in run.records:
        sheet = run.registry.sheet(run.sheet_id, record.stock)
        used = sheet.measure("body", record.lines)
        capacity = sheet.capacity("body")
        if used > capacity:
            found.append(
                {"record": record.record_id, "stock": record.stock, "over": used - capacity}
            )
    found.sort(key=lambda mark: mark["record"])
    return found
'''

with io.open(TARGET, "r", encoding="utf-8") as handle:
    current = handle.read()

if "def overflow_marks(" not in current:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(current.rstrip("\n") + "\n" + ADDITION)

print("patched %s" % TARGET)
