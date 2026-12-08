"""Grade an implementation of zonecast.report.preview_claims.

Run with ``python3 oracle.py`` from the repository root.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 6

SHEET = {
    "rules": [
        {"pattern": "north/riser-3/valve/:point", "handler": "north_riser_valves",
         "channel": "control", "example": "north/riser-3/valve/07"},
        {"pattern": "north/:riser/valve/:point", "handler": "valves",
         "channel": "control", "example": "north/riser-1/valve/02"},
        {"pattern": "north/:riser/meter/:point", "handler": "meters",
         "channel": "telemetry", "example": "north/riser-1/meter/02"},
        {"pattern": "north/**", "handler": "north_catchall", "channel": "telemetry",
         "example": "north/riser-1/spare"},
        {"pattern": "south/*/valve/:point", "handler": "valves", "channel": "control",
         "example": "south/riser-9/valve/02"},
        {"pattern": "south/**", "handler": "south_catchall", "channel": "telemetry",
         "example": "south/riser-9/valve/02"},
        {"pattern": "roof/:unit/**", "handler": "roof_units", "channel": "telemetry",
         "example": "roof/ahu-1/fan/speed"},
        {"pattern": "**", "handler": "site_catchall", "channel": "audit",
         "example": "anything/at/all"},
    ]
}

GATE = "north/**"


def workload():
    addresses = []
    for riser in ("riser-1", "riser-2", "riser-3", "riser-4", "riser-5"):
        for point in ("01", "02", "03"):
            addresses.append("north/%s/valve/%s" % (riser, point))
            addresses.append("north/%s/meter/%s" % (riser, point))
    for unit in ("ahu-1", "ahu-2", "ahu-3", "ahu-4"):
        addresses.append("roof/%s/fan/speed" % unit)
    for point in ("01", "02", "03"):
        addresses.append("south/riser-9/valve/%s" % point)
    addresses.append("west/riser-1/valve/01")
    addresses.append("basement/pump-2")
    addresses.append("north/riser-1/spare")
    return addresses


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def main():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=os.getcwd(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if proc.returncode != 0:
        fail("correctness", "the package test suite no longer passes:\n"
             + proc.stdout.decode("utf-8", "replace")[-3000:])

    try:
        from zonecast import pattern, report
        from zonecast.loader import load_sheet
    except Exception as exc:  # pragma: no cover - import failure is a hard stop
        fail("correctness", "zonecast could not be imported: %r" % (exc,))

    if not hasattr(report, "preview_claims"):
        fail("correctness", "zonecast.report has no preview_claims")

    registry = load_sheet(SHEET)
    addresses = workload()

    def reference(addrs, only=None):
        gate = pattern.compile_pattern(only) if only is not None else None
        pairs = [(r, pattern.compile_pattern(r.pattern)) for r in registry.rules()]
        out = []
        for address in addrs:
            if gate is not None and gate.match(address) is None:
                continue
            claims = []
            for rule, matcher in pairs:
                params = matcher.match(address)
                if params is None:
                    continue
                claims.append({"handler": rule.handler, "channel": rule.channel,
                               "params": params})
            out.append({"address": address, "claims": claims})
        return out

    checks = [
        ("whole workload", (addresses, None)),
        ("gated workload", (addresses, GATE)),
        ("empty input", ([], None)),
        ("repeats kept", (["north/riser-3/valve/07", "north/riser-3/valve/07",
                           "west/nothing"], None)),
        ("nothing claimed by the gate", (addresses, "nowhere/**")),
        ("single literal gate", (addresses, "roof/:unit/**")),
    ]
    for label, (addrs, only) in checks:
        want = reference(addrs, only)
        try:
            if only is None:
                got = report.preview_claims(registry, addrs)
            else:
                got = report.preview_claims(registry, addrs, only)
        except Exception as exc:
            fail("correctness", "preview_claims raised on %s: %r" % (label, exc))
        got = [dict(row) for row in got] if isinstance(got, list) else got
        if got != want:
            fail("correctness", "preview_claims disagrees on %s\n  want %r\n  got  %r"
                 % (label, want[:2], (got[:2] if isinstance(got, list) else got)))

    built = pattern.CompiledPattern.__init__
    tally = {"n": 0}

    def counted(self, *args, **kwargs):
        tally["n"] += 1
        return built(self, *args, **kwargs)

    fresh = load_sheet(SHEET)
    pattern.CompiledPattern.__init__ = counted
    try:
        report.preview_claims(fresh, addresses, GATE)
    finally:
        pattern.CompiledPattern.__init__ = built

    print("addresses in the workload: %d" % len(addresses))
    print("declarations in the sheet: %d" % len(fresh))
    print("patterns compiled: %d (threshold %d)" % (tally["n"], THRESHOLD))
    if tally["n"] <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
