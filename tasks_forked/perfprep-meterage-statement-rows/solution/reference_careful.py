
import io
import os

TARGET = os.path.join("meterage", "statements.py")

ADDITION = """

def statement_rows(readings):
    \"\"\"One statement row per reading, in the order they were handed in.\"\"\"
    cabinet = open_cabinet()
    rows = []
    for reading in readings:
        table = cabinet.compiled(reading.plan_id)
        rows.append(
            {
                "account": reading.account,
                "plan": reading.plan_id,
                "kwh": reading.kwh,
                "band": table.band_for(reading.kwh),
                "charge": table.charge(reading.kwh),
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
