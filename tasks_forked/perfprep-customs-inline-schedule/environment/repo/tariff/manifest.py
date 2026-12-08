"""Manifest-level reporting built on top of the engine."""

from collections import defaultdict


def group_by_schedule(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["schedule"]].append(row)
    return dict(grouped)


def assess_manifest(engine, rows):
    out = []
    for name, group in sorted(group_by_schedule(rows).items()):
        for row, assessment in zip(group, engine.assess_all(name, group)):
            out.append((row.get("reference", ""), assessment))
    return out


def duty_total(engine, rows):
    return round(sum(a.duty for _, a in assess_manifest(engine, rows)), 2)


def schedule_breakdown(engine, rows):
    totals = {}
    for name, group in group_by_schedule(rows).items():
        totals[name] = round(
            sum(a.duty for a in engine.assess_all(name, group)), 2)
    return totals
