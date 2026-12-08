"""Sheets filled in during a yard visit."""

from .lineage import normalise_line


def inspection_sheet(yard, client):
    """Return one clipboard row per hive in the yard, in standing order."""
    records = client.bulk_load(yard.queen_codes())
    rows = []
    for hive in yard.hives:
        record = records.get(hive.queen_code)
        rows.append(
            {
                "tag": hive.tag,
                "queen": hive.queen_code,
                "line": normalise_line(record.maternal_line) if record else None,
                "brood_frames": hive.brood_frames,
                "temper": hive.temper,
            }
        )
    return rows


def hive_card(hive, client):
    """Return the card pinned to a single hive lid."""
    record = client.record(hive.queen_code)
    return {
        "tag": hive.tag,
        "queen": hive.queen_code,
        "line": normalise_line(record.maternal_line) if record else None,
        "breeder": record.breeder if record else None,
    }


def unregistered_tags(yard, client):
    """Return the tags whose queen code the registry does not know."""
    records = client.bulk_load(yard.queen_codes())
    return sorted(h.tag for h in yard.hives if records.get(h.queen_code) is None)
