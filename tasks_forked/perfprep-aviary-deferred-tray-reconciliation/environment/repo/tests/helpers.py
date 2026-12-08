"""Fixtures shared by the test modules."""

from aviary.link import RegistryLink
from aviary.station import Station

SPECIES_CYCLE = ["PARMAJ", "ERIRUB", "TURMER", "FRICOE", "SYLATR",
                 "PHOPHO", "ACRSCI", "PRUMOD", "TROTRO", "PARCAE"]

SITE_CYCLE = ["HOLT", "SPURN", "GIBPT", "CALFMAN"]


def entry(number, **overrides):
    record = {
        "ring": "GB-%07d" % (4400000 + number,),
        "species": SPECIES_CYCLE[number % len(SPECIES_CYCLE)],
        "site": SITE_CYCLE[number % len(SITE_CYCLE)],
        "day": 1 + (number % 366),
        "age": "4",
        "handler": "kmr",
    }
    record.update(overrides)
    return record


def bad_entry(number):
    return entry(number, ring="not-a-ring")


def fresh_station(code="HOLT"):
    return Station(code, RegistryLink("registry.test.invalid"), warden="e.pye")
