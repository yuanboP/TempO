"""Reference solution: reuse the existing single-leg quote helper."""

import io
import os

SLING = os.path.join("riggingplan", "sling.py")

OLD_SELECT = '''def select_sling(node, catalog):
    """Sling that carries *node* from the point above it."""
    return catalog.smallest_rated_for(rated_load(dead_weight(node)))
'''

NEW_SELECT = '''def select_sling(node, catalog):
    """Sling that carries *node* from the point above it."""
    return sling_for_leg(node, catalog)
'''

with io.open(SLING, encoding="utf-8") as handle:
    text = handle.read()
assert OLD_SELECT in text
with io.open(SLING, "w", encoding="utf-8") as handle:
    handle.write(text.replace(OLD_SELECT, NEW_SELECT, 1))
print("naive applied")
