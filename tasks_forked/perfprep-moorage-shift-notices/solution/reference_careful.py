import io
import os

PATH = os.path.join("moorage", "notices.py")

OLD_IMPORT = "from .index import berth_holding, reservation_index"
NEW_IMPORT = "from .index import berth_holding, occupancy_index, reservation_index"

BLOCK = """

def shift_notices(marina, manifest):
    # One notice per manifest entry, in manifest order.
    held = occupancy_index(marina.berths)
    notices = []
    for entry in manifest:
        berth = held.get(canonical(entry.registration))
        if berth is None:
            notices.append(Notice(entry.registration, "arriving", None))
        elif berth.slip == entry.slip:
            notices.append(Notice(entry.registration, "holding", berth.slip))
        else:
            notices.append(Notice(entry.registration, "shifting", berth.slip))
    return notices
"""

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert OLD_IMPORT in source, "unexpected notices.py"
source = source.replace(OLD_IMPORT, NEW_IMPORT)
if not source.endswith("\n"):
    source += "\n"
source += BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied careful -> " + PATH)
