"""Reference implementation (careful) -- applies itself.

    python3 careful.py
"""

import io
import os

BODY = '\n\ndef provenance_stamps(volume):\n    """A provenance stamp for every leaf of *volume*."""\n    press = Press(volume)\n    stamps = []\n    for leaf in volume.leaves():\n        seal = press.seal(leaf.gathering_id)\n        stamps.append(\n            Stamp(\n                leaf_id=leaf.leaf_id,\n                gathering_id=leaf.gathering_id,\n                seal=seal,\n                mark=mark_for(leaf, seal),\n            )\n        )\n    return stamps\n'
EXTRA_IMPORT = 'from .press import Press\n'

path = os.path.join("quarto", "stamps.py")
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()

if EXTRA_IMPORT and EXTRA_IMPORT not in text:
    anchor = "from .registry import seal_of\n"
    text = text.replace(anchor, EXTRA_IMPORT + anchor, 1)

if "def provenance_stamps(" not in text:
    text = text.rstrip("\n") + "\n" + BODY

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(text)

init_path = os.path.join("quarto", "__init__.py")
with io.open(init_path, "r", encoding="utf-8") as handle:
    init_text = handle.read()
if "provenance_stamps" not in init_text:
    init_text = init_text.replace(
        "from .stamps import Stamp, mark_for, stamp_text",
        "from .stamps import Stamp, mark_for, provenance_stamps, stamp_text",
        1,
    )
    init_text = init_text.replace(
        '    "stamp_text",\n', '    "stamp_text",\n    "provenance_stamps",\n', 1
    )
    with io.open(init_path, "w", encoding="utf-8") as handle:
        handle.write(init_text)

print("applied careful")
