"""Apply the efficient reference implementation of harvest_digest."""

import io
import os

PATH = os.path.join("apiary", "rollup.py")

OLD_IMPORT = "from .records import BandTreatment, BandYield"
NEW_IMPORT = "from .records import BandDigest, BandTreatment, BandYield"

BODY = '''

def harvest_digest(survey, hives, harvests):
    """Per-band digest of the season's harvest, sorted by band code."""
    roster = list(hives)
    index = band_index(survey, roster)
    frames = {}
    for rec in harvests:
        frames[rec.hive_id] = frames.get(rec.hive_id, 0) + rec.frames
    counts = {}
    totals = {}
    for h in roster:
        band = index[h.hive_id]
        counts[band] = counts.get(band, 0) + 1
        totals[band] = totals.get(band, 0) + frames.get(h.hive_id, 0)
    rows = []
    for band in sorted(counts):
        total = totals[band]
        mean = round(total / float(counts[band]), 2)
        rows.append(BandDigest(band, counts[band], total, mean))
    return rows
'''


def main():
    with io.open(PATH, encoding="utf-8") as fh:
        src = fh.read()
    if OLD_IMPORT not in src:
        raise SystemExit("unexpected rollup.py imports")
    src = src.replace(OLD_IMPORT, NEW_IMPORT, 1)
    if not src.endswith("\n"):
        src += "\n"
    src += BODY
    with io.open(PATH, "w", encoding="utf-8") as fh:
        fh.write(src)
    print("applied careful -> %s" % PATH)


if __name__ == "__main__":
    main()
