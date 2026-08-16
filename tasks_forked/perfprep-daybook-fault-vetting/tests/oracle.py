
"""Oracle for perfprep-daybook-fault-vetting.

Functional gate: one pair per entry, in order, verdicts agreeing with the package's
own single-entry review; the empty list; an unknown profile.

Cost gate: stack compositions, instrumented from outside. The package memoises a
composed stack per profile, so a batch over five profiles should compose about five
stacks rather than one per entry.
"""

import sys
import types

THRESHOLD = 20


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from daybook import Entry, RejectedEntry
    import daybook.report as report
    import daybook.vetting as vetting
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "review_batch"):
    emit("FAIL(correctness)", "daybook.report.review_batch is not defined")

review_batch = report.review_batch

CALLS = {"compose": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


PROFILES = ["cash", "payroll", "capital", "petty", "transfer"]


def build(n=400):
    entries = []
    for i in range(n):
        profile = PROFILES[i % len(PROFILES)]
        account = {"payroll": "p-staff", "transfer": "t-clearing"}.get(profile, "a-main")
        amount = -1 if i % 23 == 0 else (500_000 if i % 31 == 0 else 100 + i)
        memo = "" if i % 17 == 0 else f"entry {i}"
        entries.append(Entry(f"e{i}", profile, amount, account, memo))
    return entries


ENTRIES = build()

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(vetting, "compose", "compose")
CALLS["compose"] = 0
review_batch(build())
observed = CALLS["compose"]

# ---------------------------------------------------------------- functional gate
def expected_for(entry):
    try:
        vetting.stack_for(entry.profile)(entry)
    except RejectedEntry as exc:
        return str(exc)
    return True


expected = [(e.id, expected_for(e)) for e in ENTRIES]

try:
    got = review_batch(ENTRIES)
except Exception as exc:
    emit("FAIL(correctness)", f"review_batch raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "review_batch should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} pairs, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if tuple(have) != tuple(want):
        emit("FAIL(correctness)", f"entry {i}: expected {want!r}, got {tuple(have)!r}")

if not any(v is True for _, v in expected):
    emit("FAIL(correctness)", "the workload should accept some entries")
if not any(v is not True for _, v in expected):
    emit("FAIL(correctness)", "the workload should reject some entries")

if review_batch([]) != []:
    emit("FAIL(correctness)", "an empty list should give an empty list")

try:
    review_batch([Entry("x", "no-such-profile", 1, "a-main", "m")])
except KeyError:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown profile raised {exc!r}, expected KeyError")
else:
    emit("FAIL(correctness)", "an unknown profile should raise KeyError")

print(f"NOTE stack compositions for {len(ENTRIES)} entries over {len(PROFILES)} profiles: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
