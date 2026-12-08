"""Apply the careful reference implementation of the flag sweep."""

import io
import os

BASE = open(os.path.join("codebook", "audit.py")).read()

ADDITION = '''

def _sweep(records, rules):
    """Yield the codes that fire for each record, in rule order."""
    consulted = []
    for rule in rules:
        if not rule.active:
            continue
        consulted.append((rule.code, plan_for(rule.condition)))
    for record in records:
        hits = []
        for code, plan in consulted:
            if plan.run(record):
                hits.append(code)
        yield hits


def flag_wave(records, rules):
    """Return the codes of the rules firing on each record, in order."""
    return list(_sweep(records, rules))


def flag_totals(records, rules):
    """Return how many records each consulted rule fires on."""
    totals = {}
    for rule in rules:
        if rule.active:
            totals.setdefault(rule.code, 0)
    for hits in _sweep(records, rules):
        for code in hits:
            totals[code] += 1
    return totals
'''

HEADER = '"""Wave-level audit reports."""\n\nfrom .plan import plan_for\n'

text = BASE.replace('"""Wave-level audit reports."""\n', HEADER, 1)
text = text.rstrip("\n") + "\n" + ADDITION

with io.open(os.path.join("codebook", "audit.py"), "w") as handle:
    handle.write(text)

print("applied careful reference to codebook/audit.py")
