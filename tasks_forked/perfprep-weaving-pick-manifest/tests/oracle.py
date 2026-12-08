"""Grade an implementation of loomworks.report.pick_manifest."""

import sys

sys.path.insert(0, ".")

import loomworks
from loomworks import compile as compile_mod
from loomworks import draft as draft_mod
from loomworks import report as report_mod

PICKS = 64
THRESHOLD = 2

KEYS = {"pick", "shafts", "warp_up", "float", "selvage", "weft"}


def fail(kind, message):
    print(message)
    print("FAIL(" + kind + ")")
    raise SystemExit(0)


def expected_manifest(draft):
    plan = compile_mod.build_plan(draft)
    rows = []
    for pick in range(draft.pick_count):
        rows.append({
            "pick": pick,
            "shafts": plan.lift_at(pick),
            "warp_up": plan.warp_up_at(pick),
            "float": plan.float_at(pick),
            "selvage": plan.selvage_at(pick),
            "weft": draft.weft_color(pick),
        })
    return rows


def check(got, want, label):
    if not isinstance(got, list):
        fail("correctness", label + ": expected a list, got " + type(got).__name__)
    if len(got) != len(want):
        fail("correctness", label + ": expected %d entries, got %d" % (len(want), len(got)))
    for index, (row, ref) in enumerate(zip(got, want)):
        if not isinstance(row, dict):
            fail("correctness", label + " entry %d: expected a dict" % index)
        if set(row) != KEYS:
            fail("correctness", label + " entry %d: keys %s" % (index, sorted(row)))
        for key in sorted(KEYS):
            if row[key] != ref[key]:
                fail("correctness", label + " entry %d: %s is %r, expected %r"
                     % (index, key, row[key], ref[key]))
        if not isinstance(row["shafts"], tuple):
            fail("correctness", label + " entry %d: shafts is not a tuple" % index)


func = getattr(report_mod, "pick_manifest", None)
if func is None or not callable(func):
    fail("correctness", "loomworks.report.pick_manifest is missing")

original = compile_mod.build_plan
tally = {"n": 0}


def counted(*args, **kwargs):
    tally["n"] += 1
    return original(*args, **kwargs)


patched = []
for module_name, module in list(sys.modules.items()):
    if module_name != "loomworks" and not module_name.startswith("loomworks."):
        continue
    if module is None:
        continue
    for attribute in dir(module):
        try:
            value = getattr(module, attribute)
        except Exception:
            continue
        if value is original:
            setattr(module, attribute, counted)
            patched.append((module, attribute))

workload = draft_mod.twill_draft("gate", shafts=4, ends=48, picks=PICKS)
try:
    observed = func(workload)
except Exception as error:
    fail("correctness", "pick_manifest raised %s: %s" % (type(error).__name__, error))
count = tally["n"]

for module, attribute in patched:
    setattr(module, attribute, original)

check(observed, expected_manifest(workload), "twill")

second = draft_mod.sateen_draft("facing", shafts=5, ends=35, picks=20)
check(func(second), expected_manifest(second), "sateen")

empty = draft_mod.Draft("bare", (0, 1, 2), (), ((0,), (1,), (2,)))
if func(empty) != []:
    fail("correctness", "a draft with no picks should give back an empty list")

broken = draft_mod.Draft("broken", (0, 1), (5,), ((0,), (1,)))
try:
    func(broken)
except draft_mod.DraftError:
    pass
except Exception as error:
    fail("correctness", "an unweavable draft raised %s" % type(error).__name__)
else:
    fail("correctness", "an unweavable draft did not raise DraftError")

print("correctness: ok")
print("build_plan calls on a %d-pick draft: %d (threshold: <= %d)"
      % (PICKS, count, THRESHOLD))
if count <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
