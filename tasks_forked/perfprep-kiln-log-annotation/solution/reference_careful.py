import io, os

TARGET = os.path.join("kilnworks", "analysis.py")

BLOCK = """

from .logs import Reading


def annotate_log(library, profile_name, entries):
    \"\"\"Pair each logged minute with the setpoint the schedule commanded.\"\"\"
    table = library.table_for(profile_name)
    last = len(table) - 1
    readings = []
    for entry in entries:
        if entry.minute <= 0:
            target = table[0]
        else:
            target = table[min(entry.minute, last)]
        readings.append(
            Reading(
                minute=entry.minute,
                observed_c=entry.observed_c,
                target_c=target,
                deviation_c=round(entry.observed_c - target, 4),
            )
        )
    return readings
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def annotate_log(" in src:
    raise SystemExit("annotate_log already present")
with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("applied careful ->", TARGET)
