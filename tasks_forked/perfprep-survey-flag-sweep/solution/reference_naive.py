"""Apply the naive reference implementation of the flag sweep."""

import io
import os

BASE = open(os.path.join("codebook", "audit.py")).read()

ADDITION = '''

def flag_wave(records, rules):
    """Return the codes of the rules firing on each record, in order."""
    return [
        [rule.code for rule in rules
         if rule.active and holds(rule.condition, record)]
        for record in records
    ]


def flag_totals(records, rules):
    """Return how many records each consulted rule fires on."""
    totals = {rule.code: 0 for rule in rules if rule.active}
    for hits in flag_wave(records, rules):
        for code in hits:
            totals[code] += 1
    return totals
'''

HEADER = '"""Wave-level audit reports."""\n\nfrom .rules import holds\n'

text = BASE.replace('"""Wave-level audit reports."""\n', HEADER, 1)
text = text.rstrip("\n") + "\n" + ADDITION

with io.open(os.path.join("codebook", "audit.py"), "w") as handle:
    handle.write(text)

print("applied naive reference to codebook/audit.py")
