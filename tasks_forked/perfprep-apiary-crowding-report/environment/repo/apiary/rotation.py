"""Planning which queens get replaced this season."""

from .lineage import normalise_line

RETIREMENT_AGE = 3


def rotation_plan(yard, client, season):
    """Return the hives whose queens are due for replacement, oldest first."""
    records = client.bulk_load(yard.queen_codes())
    due = []
    for hive in yard.hives:
        record = records.get(hive.queen_code)
        if record is None:
            continue
        age = season - record.hatch_year
        if age >= RETIREMENT_AGE:
            due.append(
                {
                    "tag": hive.tag,
                    "age": age,
                    "line": normalise_line(record.maternal_line),
                }
            )
    due.sort(key=lambda row: (-row["age"], row["tag"]))
    return due


def season_summary(yard, client, season):
    """Return a short summary of the rotation season for the yard."""
    plan = rotation_plan(yard, client, season)
    return {
        "yard": yard.name,
        "season": season,
        "hives": len(yard.hives),
        "due": len(plan),
        "oldest": plan[0]["tag"] if plan else None,
    }
