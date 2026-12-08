"""Reference solution: the plan's own load table feeds sling selection."""

import io
import os

SLING = os.path.join("riggingplan", "sling.py")
PLANNER = os.path.join("riggingplan", "planner.py")

OLD_SELECT = '''def select_sling(node, catalog):
    """Sling that carries *node* from the point above it."""
    return catalog.smallest_rated_for(rated_load(dead_weight(node)))
'''

NEW_SELECT = '''def select_sling(node, catalog, table=None):
    """Sling that carries *node* from the point above it."""
    if table is None:
        suspended = load_of(node)
    else:
        suspended = table.total(node)
    return catalog.smallest_rated_for(rated_load(suspended))
'''

OLD_CALL = "    sling = select_sling(node, ctx.catalog)\n"
NEW_CALL = "    sling = select_sling(node, ctx.catalog, ctx.table)\n"


def patch(path, old, new):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    assert old in text, path
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.replace(old, new, 1))


patch(SLING, OLD_SELECT, NEW_SELECT)
patch(PLANNER, OLD_CALL, NEW_CALL)
print("careful applied")
