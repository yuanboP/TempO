import os

PATH = os.path.join("assaylab", "reports.py")

ADDITION = """

def certificate_rows(layout, readings, profile):
    'One certificate record per reading, carrying the profile analytes.'
    rows = []
    for reading in readings:
        row = {"sample": reading.sample_id}
        for code in profile.codes:
            position = layout.position_of(code)
            row[code] = _reported(reading.values[position], layout.channels[position])
        rows.append(row)
    return rows
"""

with open(PATH) as handle:
    source = handle.read()

if "def certificate_rows(" not in source:
    with open(PATH, "w") as handle:
        handle.write(source.rstrip("\n") + "\n\n" + ADDITION.lstrip("\n"))
