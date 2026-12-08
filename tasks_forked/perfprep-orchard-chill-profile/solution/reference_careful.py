import io

BLOCK = """

def chill_profile(session):
    # Chill-hours figure per planted block, uncatalogued blocks included.
    view = session.mirror.snapshot()
    profile = []
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        record = view.get(block.variety)
        if record is None:
            chill = None
        else:
            chill = record.chill_hours
        profile.append(
            {
                "block": block.block_id,
                "variety": block.variety,
                "chill_hours": chill,
            }
        )
    return profile
"""

path = "grovekeep/plans.py"
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()
if "def chill_profile(" not in text:
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n" + BLOCK)
print("careful reference applied to " + path)
