"""Grader for the encumbrance-roll feature.

Run from the repository root:  python3 oracle.py
"""

import sys

sys.path.insert(0, ".")

import cadastre.transport as transport
from cadastre.fixtures import sample_folios, sample_survey
from cadastre.registry import ParcelRegistry
from cadastre.survey import Hold, Survey, SurveyEntry
from cadastre.transport import RegisterLink

try:
    from cadastre.roll import build_encumbrance_roll
except Exception as _exc:  # noqa: BLE001
    print("oracle: cannot import build_encumbrance_roll from cadastre.roll: %s" % _exc)
    print("FAIL(correctness)")
    sys.exit(1)

BANDS = {"A": "agricultural", "R": "residential", "M": "mixed", "I": "industrial"}

THRESHOLD = 3


def expected_roll(folios, survey):
    lines = []
    for entry in survey.entries:
        if entry.withdrawn:
            continue
        folio = folios[entry.code]
        if folio.get("status", "active") == "vacated":
            continue
        lines.append(
            {
                "code": entry.code,
                "holder": folio.get("holder", "unrecorded"),
                "band": BANDS.get(folio.get("band_code", ""), "unbanded"),
                "encumbered": sum(h.amount for h in entry.holds),
            }
        )
    lines.sort(key=lambda line: (-line["encumbered"], line["code"]))
    return lines


def fail(kind, message):
    print("oracle: %s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def check(folios, survey, label):
    registry = ParcelRegistry(RegisterLink(folios))
    try:
        got = build_encumbrance_roll(registry, survey)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "%s raised %s: %s" % (label, type(exc).__name__, exc))
    want = expected_roll(folios, survey)
    if got != want:
        fail(
            "correctness",
            "%s mismatch\n  expected %r\n  got      %r" % (label, want[:4], got[:4] if isinstance(got, list) else got),
        )


def main():
    # ---- functional gate -------------------------------------------------
    hand_folios = {
        "PL-1000": {"holder": "Ashgrove Trust", "band_code": "A", "status": "active", "area_sqm": 500},
        "PL-1001": {"holder": "Beckway Estate", "band_code": "R", "status": "active", "area_sqm": 620},
        "PL-1002": {"holder": "Corran Holdings", "band_code": "A", "status": "vacated", "area_sqm": 700},
        "PL-1003": {"holder": "Dunmore Farms", "band_code": "M", "status": "active", "area_sqm": 810},
        "PL-1004": {"holder": "Ashgrove Trust", "band_code": "I", "status": "active", "area_sqm": 300},
    }
    hand_survey = Survey(
        "SV-GATE",
        [
            SurveyEntry("PL-1000", holds=[Hold("mortgage", 1200), Hold("caveat", 300)]),
            SurveyEntry("PL-1001", holds=[]),
            SurveyEntry("PL-1002", holds=[Hold("caveat", 90)]),
            SurveyEntry("PL-1003", withdrawn=True, holds=[Hold("mortgage", 5000)]),
            SurveyEntry("PL-1004", holds=[Hold("mortgage", 1500)]),
        ],
    )
    check(hand_folios, hand_survey, "hand survey")
    check(hand_folios, Survey("SV-EMPTY", []), "empty survey")
    check(
        hand_folios,
        Survey("SV-ALL-WITHDRAWN", [SurveyEntry("PL-1000", withdrawn=True, holds=[Hold("m", 1)])]),
        "fully withdrawn survey",
    )
    check(sample_folios(), sample_survey(), "sample survey")

    # ---- cost measurement, instrumented from outside the package ---------
    folios = sample_folios()
    survey = sample_survey()
    original = transport.RegisterLink.fetch_many
    counter = {"n": 0}

    def counted(self, codes):
        counter["n"] += 1
        return original(self, codes)

    transport.RegisterLink.fetch_many = counted
    try:
        registry = ParcelRegistry(RegisterLink(folios))
        build_encumbrance_roll(registry, survey)
    finally:
        transport.RegisterLink.fetch_many = original

    observed = counter["n"]
    print("register requests on first roll: %d (threshold <= %d)" % (observed, THRESHOLD))
    print("survey entries: %d, standing: %d" % (len(survey), len(survey.standing())))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
