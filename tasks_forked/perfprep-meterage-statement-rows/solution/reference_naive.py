
import io
import os

TARGET = os.path.join("meterage", "statements.py")

ADDITION = """

def statement_rows(readings):
    \"\"\"One statement row per reading, in the order they were handed in.\"\"\"
    rows = []
    for reading in readings:
        result = quote(reading.plan_id, reading.kwh)
        rows.append(
            {
                "account": reading.account,
                "plan": reading.plan_id,
                "kwh": reading.kwh,
                "band": result.band,
                "charge": result.charge,
            }
        )
    return rows
"""

with io.open(TARGET, "r", encoding="utf-8") as handle:
    body = handle.read()

if "def statement_rows(" not in body:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(body.rstrip("\n") + "\n" + ADDITION)

print("patched %s" % TARGET)
