# Self-applying reference: the correct but costly implementation.
import os

PATH = os.path.join("loomcraft", "concordance.py")

ADDITION = '''
def crosswalk(local, archive):
    "Pair each local draft with the archive drafts that weave the same cloth."
    archive = list(archive)
    pairs = []
    for draft in local:
        matches = tuple(
            other for other in archive
            if canonical_form(other) == canonical_form(draft)
        )
        if matches:
            pairs.append((draft, matches))
    return pairs
'''

src = open(PATH).read().rstrip()
open(PATH, "w").write(src + "\n\n" + ADDITION.lstrip() + "\n")
