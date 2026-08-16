"""perfprep-daybook-fault-vetting -- forked from aiohttp's middleware-chain cache.

The real regression, upstream: aiohttp keeps `_cached_build_middleware`, an
lru_cache keyed on (handler, apps), which composes the middleware chain around a
handler. Its consumer is the ordinary routed-request path -- a route's handler is a
stable object, so the chain is built once per route rather than once per request.
A later feature composed the chain per call and the cache stopped being reached.

What is kept: the contract. A composed pipeline is expensive to assemble and cheap
to run; the assembly is memoised on a key that is stable across calls; a feature
that assembles per item pays the assembly N times.

What is replaced: everything a model could recognise. No HTTP, no middleware, no
aiohttp. This is a ledger package that vets journal entries through a stack of
validators. `vetting.stack_for(profile)` memoises the composed validator -- its
consumer is `post_entry`, the single-entry path -- and the request asks for a batch
review over a list of entries, most of which share a profile.

The trap at the edit site: `review_entry(entry)` is one line, correctly named, and
composes the stack itself. Mapping it over the list is the obvious implementation.

The oracle counts stack compositions, instrumented from outside.
"""
REPO = {}

REPO["daybook/__init__.py"] = '''
"""A journal-entry ledger."""

from .entries import Entry, RejectedEntry
from .ledger import Ledger

__all__ = ["Entry", "RejectedEntry", "Ledger"]
'''

REPO["daybook/entries.py"] = '''
"""Journal entries."""


class RejectedEntry(ValueError):
    """Raised when an entry does not satisfy its profile."""


class Entry:
    """One journal entry."""

    def __init__(self, entry_id, profile, amount, account, memo=""):
        self.id = entry_id
        self.profile = profile
        self.amount = amount
        self.account = account
        self.memo = memo

    def fields(self):
        return {"amount": self.amount, "account": self.account, "memo": self.memo}

    def __repr__(self):
        return f"Entry({self.id!r}, {self.profile!r})"
'''

REPO["daybook/rules.py"] = '''
"""The rules a profile is built from."""

from .entries import RejectedEntry


def positive_amount(entry):
    if entry.amount <= 0:
        raise RejectedEntry(f"{entry.id}: amount must be positive")


def known_account(entry):
    if not entry.account or not entry.account[0].isalpha():
        raise RejectedEntry(f"{entry.id}: account is not recognised")


def memo_present(entry):
    if not entry.memo.strip():
        raise RejectedEntry(f"{entry.id}: memo is required")


def amount_under(limit):
    def check(entry):
        if entry.amount > limit:
            raise RejectedEntry(f"{entry.id}: amount exceeds {limit}")
    return check


def account_prefix(prefix):
    def check(entry):
        if not entry.account.startswith(prefix):
            raise RejectedEntry(f"{entry.id}: account must start with {prefix}")
    return check


PROFILES = {
    "cash": [positive_amount, known_account, amount_under(10_000)],
    "payroll": [positive_amount, known_account, memo_present, account_prefix("p")],
    "capital": [positive_amount, known_account, amount_under(1_000_000)],
    "petty": [positive_amount, known_account, amount_under(250), memo_present],
    "transfer": [positive_amount, known_account, account_prefix("t")],
}
'''

REPO["daybook/vetting.py"] = '''
"""Composing a profile's rules into one callable."""

from .rules import PROFILES

_composed = {}


def compose(profile):
    """Fold a profile's rules into a single callable."""
    rules = PROFILES[profile]
    checked = []
    for rule in rules:
        checked.append(rule)

    def run(entry):
        for check in checked:
            check(entry)
        return True

    # folding is deliberately not free: each rule is wrapped so the composed
    # callable carries its own frame per rule
    for _ in range(len(checked)):
        inner = run

        def wrapped(entry, _inner=inner):
            return _inner(entry)

        run = wrapped
    return run


def stack_for(profile):
    """The composed callable for a profile."""
    stack = _composed.get(profile)
    if stack is None:
        stack = compose(profile)
        _composed[profile] = stack
    return stack


def review_entry(entry):
    """Vet one entry against its profile."""
    return compose(entry.profile)(entry)
'''

REPO["daybook/ledger.py"] = '''
"""The ledger."""

from .vetting import stack_for


class Ledger:
    """Accepted entries, in the order they were posted."""

    def __init__(self):
        self.posted = []
        self.rejected = []

    def post_entry(self, entry):
        """Vet an entry and post it if it passes."""
        stack_for(entry.profile)(entry)
        self.posted.append(entry)
        return entry.id

    def post_run(self, entries):
        """Post a run of entries that share one profile."""
        if not entries:
            return []
        stack = stack_for(entries[0].profile)
        out = []
        for entry in entries:
            stack(entry)
            self.posted.append(entry)
            out.append(entry.id)
        return out

    def balance(self, account):
        return sum(e.amount for e in self.posted if e.account == account)

    def count(self):
        return len(self.posted)
'''

REPO["daybook/report.py"] = '''
"""Reports over a set of entries."""

from .entries import RejectedEntry
from .vetting import review_entry


def accepted_ids(entries):
    """The ids of the entries that pass their own profile."""
    out = []
    for entry in entries:
        try:
            review_entry(entry)
        except RejectedEntry:
            continue
        out.append(entry.id)
    return out


def totals_by_account(entries):
    """How much each account is credited across these entries."""
    out = {}
    for entry in entries:
        out[entry.account] = out.get(entry.account, 0) + entry.amount
    return out


def profiles_used(entries):
    """Every profile these entries name, in first-seen order."""
    seen = []
    for entry in entries:
        if entry.profile not in seen:
            seen.append(entry.profile)
    return seen
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_daybook.py"] = '''
import unittest

from daybook import Entry, Ledger, RejectedEntry
from daybook.report import accepted_ids, profiles_used, totals_by_account
from daybook.vetting import review_entry, stack_for


def entry(i, profile="cash", amount=100, account="a-main", memo="note"):
    return Entry(f"e{i}", profile, amount, account, memo)


class TestVetting(unittest.TestCase):
    def test_review_accepts(self):
        self.assertTrue(review_entry(entry(1)))

    def test_review_rejects(self):
        with self.assertRaises(RejectedEntry):
            review_entry(entry(2, amount=-5))

    def test_stack_is_reused(self):
        self.assertIs(stack_for("cash"), stack_for("cash"))

    def test_profile_rules_differ(self):
        with self.assertRaises(RejectedEntry):
            review_entry(entry(3, profile="payroll", account="a-main"))


class TestLedger(unittest.TestCase):
    def test_post_entry(self):
        led = Ledger()
        self.assertEqual(led.post_entry(entry(4)), "e4")
        self.assertEqual(led.count(), 1)

    def test_post_run(self):
        led = Ledger()
        self.assertEqual(len(led.post_run([entry(5), entry(6)])), 2)

    def test_post_run_empty(self):
        self.assertEqual(Ledger().post_run([]), [])

    def test_balance(self):
        led = Ledger()
        led.post_entry(entry(7, amount=40))
        led.post_entry(entry(8, amount=60))
        self.assertEqual(led.balance("a-main"), 100)


class TestReport(unittest.TestCase):
    def test_accepted_ids(self):
        self.assertEqual(accepted_ids([entry(9), entry(10, amount=-1)]), ["e9"])

    def test_totals(self):
        self.assertEqual(totals_by_account([entry(11, amount=5)]), {"a-main": 5})

    def test_profiles_used(self):
        self.assertEqual(profiles_used([entry(12), entry(13, profile="petty")]),
                         ["cash", "petty"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a batch review to the report module.

`daybook.report` can already list which entries pass their own profile, total the
entries by account, and name the profiles a set of entries uses. Add a function

    review_batch(entries)

which returns a list of `(entry_id, verdict)` pairs, one per entry, in the order the
entries were given. `verdict` is `True` when the entry satisfies its profile, and
the rejection message as a string when it does not.

Every entry is reviewed against the profile it names, and several entries may name
the same profile. An empty list returns an empty list. An entry naming a profile
that does not exist raises `KeyError`.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one composed stack per profile, the way post_run does."""

import pathlib

SRC = pathlib.Path("daybook/report.py")

ADDITION = \'\'\'

def review_batch(entries):
    """Every entry with its verdict, in order."""
    from .vetting import stack_for

    out = []
    for entry in entries:
        stack = stack_for(entry.profile)
        try:
            stack(entry)
        except RejectedEntry as exc:
            out.append((entry.id, str(exc)))
        else:
            out.append((entry.id, True))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the review_entry this module already imports."""

import pathlib

SRC = pathlib.Path("daybook/report.py")

ADDITION = \'\'\'

def review_batch(entries):
    """Every entry with its verdict, in order."""
    out = []
    for entry in entries:
        try:
            review_entry(entry)
        except RejectedEntry as exc:
            out.append((entry.id, str(exc)))
        else:
            out.append((entry.id, True))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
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
'''

SPEC = dict(
    slug="daybook-fault-vetting",
    language="Python",
    mechanism="cache",
    category="accounting",
    tags=["python", "validation", "cache"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
