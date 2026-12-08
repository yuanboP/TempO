"""Apply the reference implementation of pick_manifest."""

PATH = "loomworks/report.py"

BODY = """

def pick_manifest(draft):
    \"\"\"Every pick of *draft*, laid out in weaving order.\"\"\"
    plan = build_plan(draft)
    manifest = []
    for pick in range(draft.pick_count):
        manifest.append({
            "pick": pick,
            "shafts": plan.lift_at(pick),
            "warp_up": plan.warp_up_at(pick),
            "float": plan.float_at(pick),
            "selvage": plan.selvage_at(pick),
            "weft": draft.weft_color(pick),
        })
    return manifest
"""

with open(PATH) as handle:
    source = handle.read()
if "def pick_manifest(" not in source:
    source = source.rstrip("\n") + "\n" + BODY
with open(PATH, "w") as handle:
    handle.write(source)
print("applied careful pick_manifest")
