"""Apply the efficient reference implementation of digest_yard."""

import io
import os

PATH = os.path.join("apiary", "vitality.py")

BODY = '''

def digest_yard(session, yard):
    """Vitality digest for a whole yard."""
    hives = sorted(yard.hives, key=lambda h: h.hive_id)
    frame = [GaugeRequest(hive.hive_id) for hive in hives]
    readings = by_hive(session.submit(frame))
    entries = []
    for hive in hives:
        score = vitality_score(readings[hive.hive_id], hive)
        entries.append({"hive_id": hive.hive_id, "score": score, "band": band(score)})
    weakest = None
    if entries:
        ranked = sorted(entries, key=lambda e: (e["score"], e["hive_id"]))
        weakest = ranked[0]["hive_id"]
    return {"yard": yard.name, "entries": entries, "weakest": weakest}
'''

IMPORTS = "from .link import GaugeRequest\nfrom .telemetry import by_hive\n"


def main():
    with io.open(PATH, encoding="utf-8") as fh:
        src = fh.read()
    src = src.split("\n\ndef digest_yard(")[0].rstrip("\n") + "\n"
    if "from .link import GaugeRequest" not in src:
        head, sep, tail = src.partition('"""\n')
        src = head + sep + "\n" + IMPORTS + tail.lstrip("\n")
    with io.open(PATH, "w", encoding="utf-8") as fh:
        fh.write(src + BODY)


if __name__ == "__main__":
    main()
