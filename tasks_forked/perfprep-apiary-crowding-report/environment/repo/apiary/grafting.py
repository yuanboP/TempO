"""Choosing which hives to graft queen cells from."""

from .lineage import line_family, normalise_line

MIN_BROOD_FRAMES = 5


def graft_candidates(yard, client, family=None):
    """Return the hives worth grafting from, strongest brood nest first."""
    records = client.bulk_load(yard.queen_codes())
    candidates = []
    for hive in yard.hives:
        record = records.get(hive.queen_code)
        if record is None or hive.brood_frames < MIN_BROOD_FRAMES:
            continue
        line = normalise_line(record.maternal_line)
        if family is not None and line_family(line) != family:
            continue
        candidates.append({"tag": hive.tag, "line": line, "brood_frames": hive.brood_frames})
    candidates.sort(key=lambda row: (-row["brood_frames"], row["tag"]))
    return candidates


def families_present(yard, client):
    """Return the maternal line families standing in the yard."""
    records = client.bulk_load(yard.queen_codes())
    found = set()
    for hive in yard.hives:
        record = records.get(hive.queen_code)
        if record is not None:
            found.add(line_family(record.maternal_line))
    return sorted(found)
