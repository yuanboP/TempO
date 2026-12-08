import os

PATH = os.path.join("assaylab", "reports.py")

ADDITION = """

def certificate_rows(layout, readings, profile):
    'One certificate record per reading, carrying the profile analytes.'
    ordinals = layout.ordinals()
    plan = []
    for code in profile.codes:
        position = ordinals.get(canonical_code(code))
        if position is None:
            raise UnknownChannel(code)
        plan.append((code, position, layout.channels[position]))
    rows = []
    for reading in readings:
        row = {"sample": reading.sample_id}
        for code, position, channel in plan:
            row[code] = _reported(reading.values[position], channel)
        rows.append(row)
    return rows
"""

with open(PATH) as handle:
    source = handle.read()

if "def certificate_rows(" not in source:
    with open(PATH, "w") as handle:
        handle.write(source.rstrip("\n") + "\n\n" + ADDITION.lstrip("\n"))
