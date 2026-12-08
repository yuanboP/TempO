# Self-applying reference: the careful implementation.
import os

PATH = os.path.join("loomcraft", "concordance.py")

ADDITION = '''
def crosswalk(local, archive):
    "Pair each local draft with the archive drafts that weave the same cloth."
    local = list(local)
    archive = list(archive)
    if not local or not archive:
        return []
    held = {}
    for draft, form in zip(archive, canonical_forms(archive)):
        bucket = held.get(form)
        if bucket is None:
            bucket = []
            held[form] = bucket
        bucket.append(draft)
    pairs = []
    for draft, form in zip(local, canonical_forms(local)):
        matches = held.get(form)
        if not matches:
            continue
        pairs.append((draft, tuple(matches)))
    return pairs
'''

src = open(PATH).read().rstrip()
open(PATH, "w").write(src + "\n\n" + ADDITION.lstrip() + "\n")
