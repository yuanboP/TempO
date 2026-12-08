import io, os

TARGET = os.path.join("vaultworks", "drafting.py")

ADDITION = """

def draft_manifest(box):
    \"\"\"Draft the carrier's manifest for `box`.\"\"\"
    return [describe_folio(ref) for ref in box.refs]
"""

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def draft_manifest(" not in source:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("applied naive -> " + TARGET)
