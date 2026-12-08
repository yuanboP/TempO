"""Grader for the crowding-report feature. Run with python3 from the repo root."""

import sys

sys.path.insert(0, ".")

from apiary import lineage, registry
from apiary._ledger import LEDGER
from apiary.registry import RegistryClient
from apiary.yard import Hive, Yard

THRESHOLD = 3


def workload_yard():
    yard = Yard("Wether Fell")
    codes = ["QR-%04d" % n for n in range(1, 25)]
    for index, code in enumerate(codes):
        yard.add(Hive("WF-%02d" % (index + 1), code, brood_frames=3 + (index % 8)))
    yard.add(Hive("WF-25", "QR-8100"))
    yard.add(Hive("WF-26", "QR-8101"))
    return yard


def expected_for(yard):
    lines = {}
    for hive in yard.hives:
        row = LEDGER.get(hive.queen_code)
        lines[hive.tag] = row["maternal_line"] if row else None
    groups = {}
    for tag, line in lines.items():
        if line is not None:
            groups.setdefault(line, []).append(tag)
    report = []
    for tag in sorted(lines):
        line = lines[tag]
        shared = sorted(t for t in groups.get(line, []) if t != tag)
        report.append({"tag": tag, "line": line, "shares_with": shared})
    return report


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def check(report, expected, label):
    if not isinstance(report, list):
        fail("correctness", "%s: expected a list, got %r" % (label, type(report)))
    if len(report) != len(expected):
        fail("correctness", "%s: expected %d entries, got %d" % (label, len(expected), len(report)))
    for got, want in zip(report, expected):
        if not isinstance(got, dict):
            fail("correctness", "%s: entry is not a dict: %r" % (label, got))
        if set(got) != {"tag", "line", "shares_with"}:
            fail("correctness", "%s: entry keys are %r" % (label, sorted(got)))
        if got["tag"] != want["tag"]:
            fail("correctness", "%s: expected tag %r, got %r" % (label, want["tag"], got["tag"]))
        if got["line"] != want["line"]:
            fail("correctness", "%s: %s line is %r, expected %r"
                 % (label, want["tag"], got["line"], want["line"]))
        if list(got["shares_with"]) != want["shares_with"]:
            fail("correctness", "%s: %s shares_with is %r, expected %r"
                 % (label, want["tag"], got["shares_with"], want["shares_with"]))


def main():
    crowding_report = getattr(lineage, "crowding_report", None)
    if crowding_report is None:
        fail("correctness", "apiary.lineage.crowding_report is missing")

    yard = workload_yard()
    check(crowding_report(yard, RegistryClient()), expected_for(yard), "workload yard")

    empty = Yard("Empty")
    if crowding_report(empty, RegistryClient()) != []:
        fail("correctness", "an empty yard should report nothing")

    twins = Yard("Twins")
    twins.add(Hive("TW-02", "QR-0005"))
    twins.add(Hive("TW-01", "QR-0005"))
    twins.add(Hive("TW-03", "QR-9500"))
    check(crowding_report(twins, RegistryClient()), expected_for(twins), "twin yard")

    unknown_only = Yard("Strangers")
    unknown_only.add(Hive("ST-01", "QR-9600"))
    unknown_only.add(Hive("ST-02", "QR-9601"))
    check(crowding_report(unknown_only, RegistryClient()), expected_for(unknown_only), "stranger yard")

    seen = {"dispatches": 0}
    real_dispatch = registry.dispatch

    def counted(codes):
        seen["dispatches"] += 1
        return real_dispatch(codes)

    registry.dispatch = counted
    try:
        crowding_report(workload_yard(), RegistryClient())
    finally:
        registry.dispatch = real_dispatch

    print("registry dispatches on first use: %d (threshold: %d)" % (seen["dispatches"], THRESHOLD))
    if seen["dispatches"] <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
