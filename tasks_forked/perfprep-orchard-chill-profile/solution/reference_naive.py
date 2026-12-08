import io

BLOCK = """
from .lookup import variety_record


def chill_profile(session):
    # Chill-hours figure per planted block, uncatalogued blocks included.
    profile = []
    for block in sorted(session.blocks, key=lambda b: b.block_id):
        try:
            chill = variety_record(session, block.variety).chill_hours
        except KeyError:
            chill = None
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
print("naive reference applied to " + path)
