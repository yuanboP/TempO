"""Reference implementation (naive but correct). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("bindery", "bindery.py")

METHOD = '''
    def leaf_markers(self, gathering: Gathering) -> List[tuple]:
        return [(leaf.slug, leaf_marker(gathering, leaf)) for leaf in gathering.leaves]
'''

with io.open(TARGET, "r", encoding="utf-8") as fh:
    source = fh.read()

if "def leaf_markers" in source:
    raise SystemExit("leaf_markers already present")

if not source.endswith("\n"):
    source += "\n"

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(source + METHOD)

print("patched %s (naive)" % TARGET)
