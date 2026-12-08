import os

PATH = os.path.join("foundry", "certs.py")

ADDITION = """def certificate_lines(bench, heat):
    limits = limits_for(heat.grade)
    lines = []
    for ingot in heat.ingots:
        profile = ingot_profile(bench, ingot, limits)
        if profile is None:
            continue
        line = "{0}/{1} {2} {3}".format(
            heat.number, profile.tag, profile.mould, profile.dominant
        )
        if profile.flagged:
            line = line + " !" + ",".join(profile.flagged)
        lines.append(line)
    return lines
"""

source = open(PATH).read()
marker = "\n\ndef certificate_lines("
if marker in source:
    source = source[: source.index(marker)]
open(PATH, "w").write(source.rstrip("\n") + "\n\n\n" + ADDITION)
print("patched " + PATH)
