"""Grader for the `explain_zones` feature.

Run from the repository root:  python3 oracle.py
"""

import os
import subprocess
import sys

THRESHOLD = 12
ZONE_COUNT = 240

SOURCES = [
    ("sandy",
     "# front row\n"
     "when moisture < 30 and temp > 18 then water 6\n"
     "when rain_mm > 4 then hold\n"
     "otherwise hold\n"),
    ("loam",
     "when moisture < 20 then water 9\n"
     "when wind > 30 then hold\n"
     "otherwise water 2\n"),
    ("clay",
     "when moisture < 12 and hours_since > 20 then water 14\n"
     "otherwise hold\n"),
    ("pots",
     "when moisture < 40 then water 3\n"
     "when temp > 30 then water 5\n"
     "otherwise hold\n"),
]

PRELUDE = '''
import sys
sys.path.insert(0, %r)
from grove.zones import Reading, Zone

SOURCES = %r
ZONE_COUNT = %d


def build(count):
    zones = []
    readings = {}
    for i in range(count):
        name, source = SOURCES[i %% len(SOURCES)]
        zone_id = "%%s-%%03d" %% (name, i)
        zones.append(Zone(zone_id, "bed %%d" %% i, source, 1.0 + i %% 7))
        readings[zone_id] = Reading(
            moisture=(i * 7) %% 60,
            temp=10 + (i * 3) %% 25,
            rain_mm=(i %% 9) * 0.8,
            wind=(i %% 11) * 4.0,
            hours_since=(i %% 13) * 3.0,
        )
    return zones, readings
'''

GATE = '''
from grove import scheduler
from grove.rules import evaluate, load_ruleset

if not hasattr(scheduler, "explain_zones"):
    print("MISSING explain_zones")
    raise SystemExit(1)

zones, readings = build(37)
try:
    got = scheduler.explain_zones(zones, readings)
except Exception as exc:
    print("RAISED %s: %s" % (type(exc).__name__, exc))
    raise SystemExit(1)

if not isinstance(got, list) or len(got) != len(zones):
    print("SHAPE expected a list of %d, got %r" % (len(zones), type(got)))
    raise SystemExit(1)

want = []
for zone in zones:
    ruleset = load_ruleset(zone.rule_source)
    index, action, minutes = evaluate(ruleset, readings[zone.zone_id])
    if index >= 0:
        terms = [term.text for term in ruleset.clauses[index].terms]
    else:
        terms = []
    want.append({
        "zone": zone.zone_id,
        "clause": index,
        "action": action,
        "minutes": minutes,
        "terms": terms,
    })

for expected, actual in zip(want, got):
    if not isinstance(actual, dict):
        print("SHAPE entry is %r not a dict" % (type(actual),))
        raise SystemExit(1)
    for key in ("zone", "clause", "action", "minutes", "terms"):
        if key not in actual:
            print("MISSING key %r in %r" % (key, actual))
            raise SystemExit(1)
    if list(actual["terms"]) != expected["terms"]:
        print("WRONG terms for %s: %r != %r"
              % (expected["zone"], list(actual["terms"]), expected["terms"]))
        raise SystemExit(1)
    for key in ("zone", "clause", "action", "minutes"):
        if actual[key] != expected[key]:
            print("WRONG %s for %s: %r != %r"
                  % (key, expected["zone"], actual[key], expected[key]))
            raise SystemExit(1)

seen = set()
for entry in got:
    if entry["clause"] >= 0:
        seen.add("hit")
    else:
        seen.add("fallback")
if len(seen) < 2:
    print("WORKLOAD did not exercise both branches")
    raise SystemExit(1)

print("GATE OK")
'''

COUNT = '''
import grove.dsl as dsl
from grove import scheduler

_real_parse = dsl.parse
_calls = []


def _counted(source):
    _calls.append(source)
    return _real_parse(source)


dsl.parse = _counted

zones, readings = build(ZONE_COUNT)
scheduler.explain_zones(zones, readings)

dsl.parse = _real_parse
print("COUNT %d" % len(_calls))
'''


def run(fragment, root):
    script = (PRELUDE % (root, SOURCES, ZONE_COUNT)) + fragment
    return subprocess.run([sys.executable, "-c", script], cwd=root,
                          capture_output=True, text=True)


def main():
    # repo root, not this file's dir: the oracle lives in /tests, the repo in /app
    root = os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd()

    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=root, capture_output=True, text=True)
    if tests.returncode != 0:
        sys.stdout.write(tests.stderr[-2000:])
        print("existing tests do not pass")
        print("FAIL(correctness)")
        return 1

    gate = run(GATE, root)
    if gate.returncode != 0 or "GATE OK" not in gate.stdout:
        sys.stdout.write(gate.stdout[-2000:])
        sys.stdout.write(gate.stderr[-2000:])
        print("FAIL(correctness)")
        return 1

    counted = run(COUNT, root)
    if counted.returncode != 0:
        sys.stdout.write(counted.stdout[-2000:])
        sys.stdout.write(counted.stderr[-2000:])
        print("FAIL(correctness)")
        return 1

    line = [l for l in counted.stdout.splitlines() if l.startswith("COUNT ")]
    if not line:
        sys.stdout.write(counted.stdout[-2000:])
        print("FAIL(correctness)")
        return 1
    count = int(line[-1].split()[1])

    print("zones in workload: %d" % ZONE_COUNT)
    print("distinct rulesets: %d" % len(SOURCES))
    print("observed grove.dsl.parse calls: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
