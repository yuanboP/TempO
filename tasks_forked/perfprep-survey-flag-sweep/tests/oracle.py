"""Grade the flag-sweep feature.

Correctness first, then how many condition compiles the first sweep costs.
"""

import sys

sys.path.insert(0, ".")

import codebook
from codebook import audit
from codebook import plan as plan_module
from codebook.rules import load_rules

LIMIT = 15

ROWS = [
    {"code": "F01", "condition": "hours > 60 and employed == 1",
     "severity": "warn"},
    {"code": "F02", "condition": "missing(income) and employed == 1",
     "severity": "note"},
    {"code": "F03", "condition": "age < 16 or age > 95",
     "severity": "reject"},
    {"code": "F04", "condition": "region in ['north', 'west'] and hours < 5",
     "severity": "note"},
    {"code": "F05", "condition": "not missing(income) and income < 0",
     "severity": "reject"},
    {"code": "F06", "condition": "missing(region)", "active": False},
]

RULES = load_rules(ROWS)
REGIONS = ["north", "south", "east", "west"]


def build_records(count):
    records = []
    for i in range(count):
        record = {
            "age": (i * 7) % 100,
            "hours": (i * 13) % 90,
            "employed": i % 2,
        }
        if i % 5:
            record["region"] = REGIONS[i % 4]
        if i % 3:
            record["income"] = (i * 1000) % 70000 - (3000 if i % 11 == 0 else 0)
        records.append(record)
    return records


RECORDS = build_records(240)


def expected_wave(records, rules):
    out = []
    for record in records:
        hits = []
        for rule in rules:
            if not rule.active:
                continue
            if plan_module.compile_plan(rule.condition).run(record):
                hits.append(rule.code)
        out.append(hits)
    return out


def expected_totals(records, rules):
    totals = {}
    for rule in rules:
        if rule.active:
            totals[rule.code] = 0
    for hits in expected_wave(records, rules):
        for code in hits:
            totals[code] += 1
    return totals


def fail(kind, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


sweep = getattr(audit, "flag_wave", None)
totals_fn = getattr(audit, "flag_totals", None)
if sweep is None or totals_fn is None:
    fail("correctness", "codebook.audit is missing flag_wave/flag_totals")

original = plan_module.compile_plan
seen = [0]


def counting_compile(source):
    seen[0] += 1
    return original(source)


patched = []
for name, module in list(sys.modules.items()):
    if name != "codebook" and not name.startswith("codebook."):
        continue
    if module is None:
        continue
    for attr, value in list(vars(module).items()):
        if value is original:
            setattr(module, attr, counting_compile)
            patched.append((module, attr))

try:
    observed_wave = audit.flag_wave(RECORDS, RULES)
finally:
    count = seen[0]
    for module, attr in patched:
        setattr(module, attr, original)

want_wave = expected_wave(RECORDS, RULES)
if observed_wave != want_wave:
    for i, (got, want) in enumerate(zip(observed_wave, want_wave)):
        if got != want:
            fail("correctness",
                 "record %d: got %r, expected %r" % (i, got, want))
    fail("correctness", "flag_wave returned %d entries, expected %d"
         % (len(observed_wave), len(want_wave)))

if audit.flag_totals(RECORDS, RULES) != expected_totals(RECORDS, RULES):
    fail("correctness", "flag_totals disagrees with flag_wave")

if audit.flag_wave([], RULES) != []:
    fail("correctness", "flag_wave on no records should return []")

if audit.flag_wave(RECORDS[:3], []) != [[], [], []]:
    fail("correctness", "flag_wave with no rules should return empty lists")

off = load_rules([{"code": "Z01", "condition": "true", "active": False}])
if audit.flag_wave(RECORDS[:2], off) != [[], []]:
    fail("correctness", "inactive rules must not be consulted")
if audit.flag_totals(RECORDS[:2], off) != {}:
    fail("correctness", "inactive rules must not appear in flag_totals")

quiet = load_rules([{"code": "Z02", "condition": "age > 500"}])
if audit.flag_totals(RECORDS[:4], quiet) != {"Z02": 0}:
    fail("correctness", "rules that never fire must be reported as 0")

ordered = load_rules([
    {"code": "B", "condition": "age >= 0"},
    {"code": "A", "condition": "age >= 0"},
])
if audit.flag_wave(RECORDS[:1], ordered) != [["B", "A"]]:
    fail("correctness", "codes must follow the order of the rules given")

print("records: %d" % len(RECORDS))
print("active rules: %d" % sum(1 for rule in RULES if rule.active))
print("condition compiles during the first sweep: %d" % count)
print("threshold: %d" % LIMIT)

if count <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
