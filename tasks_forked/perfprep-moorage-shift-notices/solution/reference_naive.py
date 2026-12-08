import io
import os

PATH = os.path.join("moorage", "notices.py")

BLOCK = """

def shift_notices(marina, manifest):
    # One notice per manifest entry, in manifest order.
    return [berth_notice(marina, entry.registration, entry.slip) for entry in manifest]
"""

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert "def berth_notice(" in source, "unexpected notices.py"
if not source.endswith("\n"):
    source += "\n"
source += BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied naive -> " + PATH)
