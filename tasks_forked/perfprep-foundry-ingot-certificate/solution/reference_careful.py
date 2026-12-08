import os

PATH = os.path.join("foundry", "certs.py")

ADDITION = """def certificate_lines(bench, heat):
    limits = limits_for(heat.grade)
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    lines = []
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        flagged = trace_excess(composition, limits)
        line = "{0}/{1} {2} {3}".format(
            heat.number, ingot.tag, ingot.mould, dominant_element(composition)
        )
        if flagged:
            line = line + " !" + ",".join(flagged)
        lines.append(line)
    return lines
"""

source = open(PATH).read()
marker = "\n\ndef certificate_lines("
if marker in source:
    source = source[: source.index(marker)]
open(PATH, "w").write(source.rstrip("\n") + "\n\n\n" + ADDITION)
print("patched " + PATH)
