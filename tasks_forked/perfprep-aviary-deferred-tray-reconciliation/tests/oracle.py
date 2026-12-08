#!/usr/bin/env python3
"""Grader for the deferred-tray feature. Run with python3 from the repo root."""

import os
import sys
import unittest

sys.path.insert(0, os.getcwd())

SPECIES_CYCLE = ["PARMAJ", "ERIRUB", "TURMER", "FRICOE", "SYLATR",
                 "PHOPHO", "ACRSCI", "PRUMOD", "TROTRO", "PARCAE"]
SITE_CYCLE = ["HOLT", "SPURN", "GIBPT", "CALFMAN"]

THRESHOLD = 6


def verdict(tag, note=""):
    if note:
        print(note)
    print("%s(%s)" % ("PASS" if tag == "efficient" else "FAIL", tag))
    raise SystemExit(0 if tag == "efficient" else 1)


def make_entry(number, **overrides):
    record = {
        "ring": "GB-%07d" % (5100000 + number,),
        "species": SPECIES_CYCLE[number % len(SPECIES_CYCLE)],
        "site": SITE_CYCLE[number % len(SITE_CYCLE)],
        "day": 1 + (number % 366),
        "handler": "oracle",
    }
    record.update(overrides)
    return record


# ---------------------------------------------------------------- gate: repo
buffer = open(os.devnull, "w")
suite = unittest.TestLoader().discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(stream=buffer, verbosity=0).run(suite)
if not result.wasSuccessful():
    verdict("correctness",
            "the package's own tests no longer pass (%d failures, %d errors)"
            % (len(result.failures), len(result.errors)))

try:
    import aviary.intake as intake
    import aviary.link as link
    from aviary.link import RegistryLink
    from aviary.station import Station
except Exception as exc:  # pragma: no cover
    verdict("correctness", "the package will not import: %r" % (exc,))

reconcile = getattr(intake, "reconcile_deferred", None)
if not callable(reconcile):
    verdict("correctness", "aviary.intake.reconcile_deferred is missing")


# ------------------------------------------------------- gate: new behaviour
def build_tray(count, bad_every=5):
    tray = []
    expected = []
    for number in range(1, count + 1):
        if number % bad_every == 0:
            kind = number % (bad_every * 3)
            if kind == 0:
                row = make_entry(number, species="QQQQQQ")
            elif kind == bad_every:
                row = make_entry(number, ring="7788")
            else:
                row = make_entry(number, day="whenever")
            expected.append(("rejected", row["ring"]))
        else:
            row = make_entry(number)
            expected.append(("lodged", row["ring"]))
        tray.append(row)
    return tray, expected


def check(outcomes, tray, expected, station):
    if not isinstance(outcomes, (list, tuple)):
        verdict("correctness", "reconcile_deferred did not return a sequence")
    if len(outcomes) != len(tray):
        verdict("correctness",
                "expected %d outcomes, got %d" % (len(tray), len(outcomes)))
    for index, (outcome, (state, ring)) in enumerate(zip(outcomes, expected)):
        for attribute in ("ring", "state", "detail"):
            if not hasattr(outcome, attribute):
                verdict("correctness",
                        "outcome %d has no %r" % (index, attribute))
        if outcome.state != state:
            verdict("correctness",
                    "outcome %d: expected state %r, got %r"
                    % (index, state, outcome.state))
        if state == "lodged":
            if str(outcome.ring).upper() != ring.upper():
                verdict("correctness",
                        "outcome %d: expected ring %r, got %r"
                        % (index, ring, outcome.ring))
            stored = station.retrieve(outcome.detail)
            if stored is None:
                verdict("correctness",
                        "outcome %d: %r is not a registry reference"
                        % (index, outcome.detail))
            if stored["ring"] != ring.upper():
                verdict("correctness",
                        "outcome %d: reference %r holds %r"
                        % (index, outcome.detail, stored["ring"]))
            if stored["species"] != tray[index]["species"]:
                verdict("correctness",
                        "outcome %d: lodged record does not match" % (index,))
        else:
            if not outcome.detail:
                verdict("correctness",
                        "outcome %d: rejection carries no reason" % (index,))
            if station.retrieve(outcome.detail) is not None:
                verdict("correctness",
                        "outcome %d: rejected record was lodged" % (index,))


gate_station = Station("HOLT", RegistryLink("registry.oracle.invalid"),
                       warden="oracle")
gate_tray, gate_expected = build_tray(17)
try:
    gate_outcomes = reconcile(gate_station, gate_tray)
except Exception as exc:
    verdict("correctness", "reconcile_deferred raised %r" % (exc,))
check(gate_outcomes, gate_tray, gate_expected, gate_station)

empty_station = Station("SPURN", RegistryLink(), warden="oracle")
try:
    if list(reconcile(empty_station, [])) != []:
        verdict("correctness", "an empty tray should produce no outcomes")
except Exception as exc:
    verdict("correctness", "reconcile_deferred raised on an empty tray: %r"
            % (exc,))

all_bad = [make_entry(n, ring="nope") for n in range(1, 5)]
bad_station = Station("GIBPT", RegistryLink(), warden="oracle")
try:
    bad_outcomes = reconcile(bad_station, all_bad)
except Exception as exc:
    verdict("correctness", "reconcile_deferred raised on a tray of rejects: %r"
            % (exc,))
if len(bad_outcomes) != 4 or any(o.state != "rejected" for o in bad_outcomes):
    verdict("correctness", "a tray of rejects should produce four rejections")


# --------------------------------------------------------- instrumented run
tally = {"n": 0}
original = link.RegistryLink.submit


def counted(self, consignment):
    tally["n"] += 1
    return original(self, consignment)


link.RegistryLink.submit = counted

work_station = Station("CALFMAN", RegistryLink("registry.oracle.invalid"),
                       warden="oracle")
work_tray, work_expected = build_tray(90)
lodged = sum(1 for state, _ in work_expected if state == "lodged")

try:
    work_outcomes = reconcile(work_station, work_tray)
finally:
    link.RegistryLink.submit = original

check(work_outcomes, work_tray, work_expected, work_station)

observed = tally["n"]
print("tray of %d records (%d lodgeable)" % (len(work_tray), lodged))
print("registry submissions observed: %d" % (observed,))
print("threshold: %d" % (THRESHOLD,))

if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
