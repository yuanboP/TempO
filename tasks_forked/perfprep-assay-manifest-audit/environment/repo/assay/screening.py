"""Screening operations run over parcels at the intake gate."""

from .bench import Bench, BenchPool
from .catalogue import load_catalogue
from .models import Manifest, Parcel, Verdict


def screen_one(parcel: Parcel) -> Verdict:
    """Grade a single parcel. Backs the ``assay screen`` gate-side command."""
    catalogue = load_catalogue()
    return Bench(parcel.grade_code, catalogue[parcel.grade_code]).evaluate(parcel)


def screen_lot(parcels):
    """Grade every parcel in a lot, keeping the order they were weighed in."""
    pool = BenchPool(load_catalogue())
    return [pool.bench(parcel.grade_code).evaluate(parcel) for parcel in parcels]


def recheck_holds(parcels):
    """Re-run the parcels that came back on hold and report the ones that stuck."""
    pool = BenchPool(load_catalogue())
    stuck = []
    for parcel in parcels:
        verdict = pool.bench(parcel.grade_code).evaluate(parcel)
        if verdict.status == "hold":
            stuck.append(verdict)
    return stuck


def tally_by_grade(parcels):
    """Count clear/hold outcomes per grade code."""
    pool = BenchPool(load_catalogue())
    rows = {}
    for parcel in parcels:
        verdict = pool.bench(parcel.grade_code).evaluate(parcel)
        row = rows.setdefault(verdict.grade_code, {"clear": 0, "hold": 0})
        row[verdict.status] += 1
    return rows


def flag_index(parcels):
    """Map every flag code raised to the parcel ids that raised it."""
    pool = BenchPool(load_catalogue())
    index = {}
    for parcel in parcels:
        verdict = pool.bench(parcel.grade_code).evaluate(parcel)
        for code in verdict.flags:
            index.setdefault(code, []).append(verdict.parcel_id)
    return index


def heaviest_hold(manifest: Manifest):
    """The id of the heaviest parcel on the manifest that came back on hold."""
    pool = BenchPool(load_catalogue())
    best = None
    for parcel in manifest.parcels:
        verdict = pool.bench(parcel.grade_code).evaluate(parcel)
        if verdict.status != "hold":
            continue
        if best is None or parcel.mass_kg > best[1]:
            best = (parcel.parcel_id, parcel.mass_kg)
    return None if best is None else best[0]
