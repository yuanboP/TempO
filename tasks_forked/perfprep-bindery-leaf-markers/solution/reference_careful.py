"""Reference implementation (careful). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("bindery", "bindery.py")

METHOD = '''
    def leaf_markers(self, gathering: Gathering) -> List[tuple]:
        seal = self.seals.seal(gathering)
        rows = []
        for leaf in gathering.leaves:
            rows.append((leaf.slug, blend(seal, leaf.slug)))
        return rows
'''

with io.open(TARGET, "r", encoding="utf-8") as fh:
    source = fh.read()

if "def leaf_markers" in source:
    raise SystemExit("leaf_markers already present")

if not source.endswith("\n"):
    source += "\n"

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(source + METHOD)

print("patched %s (careful)" % TARGET)
