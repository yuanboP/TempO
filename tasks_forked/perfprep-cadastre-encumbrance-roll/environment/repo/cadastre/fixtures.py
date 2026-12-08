"""Sample folios and surveys used by the tests and the demo script."""

from .survey import Hold, Survey, SurveyEntry

_BAND_CYCLE = ["A", "R", "M", "I"]
_HOLDERS = ["Ashgrove Trust", "Beckway Estate", "Corran Holdings", "Dunmore Farms"]


def sample_folios(count=48):
    folios = {}
    for i in range(count):
        code = "PL-%04d" % (1000 + i)
        folios[code] = {
            "holder": _HOLDERS[i % len(_HOLDERS)],
            "band_code": _BAND_CYCLE[i % len(_BAND_CYCLE)],
            "status": "vacated" if i % 11 == 7 else "active",
            "area_sqm": 500 + (i * 37) % 900,
        }
    return folios


def sample_survey(count=48):
    entries = []
    for i in range(count):
        code = "PL-%04d" % (1000 + i)
        holds = []
        if i % 3 == 0:
            holds.append(Hold("mortgage", 100000 + i * 250))
        if i % 5 == 0:
            holds.append(Hold("caveat", 4000 + i * 10))
        entries.append(SurveyEntry(code, withdrawn=(i % 13 == 4), holds=holds))
    return Survey("SV-2031-A", entries)
