#!/usr/bin/env python3
"""Apply suggest_all to atlas/search.py."""

ADDITION = """

def suggest_all(atlas, fragments, limit=5):
    \"\"\"The most populous names under each fragment.\"\"\"
    out = {}
    cursors = []
    for shard in atlas.shards:
        cursors.append(shard.ladder().cursor())
    for fragment in fragments:
        if fragment in out:
            continue
        rows = []
        for cursor in cursors:
            rows.extend(cursor.walk(fragment))
        rows.sort(key=lambda e: (-e.population, e.key))
        out[fragment] = [e.name for e in rows[:limit]]
    return out
"""

with open("atlas/search.py", "r", encoding="utf-8") as fh:
    text = fh.read()
if "def suggest_all(" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION
with open("atlas/search.py", "w", encoding="utf-8") as fh:
    fh.write(text)
print("careful applied")
