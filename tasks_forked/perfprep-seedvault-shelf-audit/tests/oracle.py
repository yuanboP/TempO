"""Oracle for vaultgrid / shelf-audit. Run with python3 from the repo root."""

import subprocess
import sys

RULES = 6
WORKLOAD = 120
THRESHOLD = 30

PRELUDE = r"""
import sys
sys.path.insert(0, '.')

GENERA = ['ZEA', 'ORY', 'TRI', 'HOR', 'SOL', 'AVE']
REGIONS = ['KE', 'PE', 'IN', 'ET', 'MX', 'TR']

DOCUMENT = {
    'name': 'svalbard-2029',
    'rules': [
        {'label': 'andean-potato', 'pattern': 'SOL-*-PE-**',
         'vault': 'V-COLD-1', 'capacity': 400},
        {'label': 'east-africa-maize', 'pattern': 'ZEA-*-KE-**',
         'vault': 'V-COLD-2', 'capacity': 300},
        {'label': 'anatolian-wheat', 'pattern': 'TRI-*-TR-**',
         'vault': 'V-DRY-1', 'capacity': 250},
        {'label': 'barley-any', 'pattern': 'HOR-**',
         'vault': 'V-DRY-2', 'capacity': 200},
        {'label': 'indian-rice', 'pattern': 'ORY-*-IN-**',
         'vault': 'V-COLD-3', 'capacity': 350},
        {'label': 'oats-wide', 'pattern': 'AVE-*-*-**',
         'vault': 'V-AMBIENT', 'capacity': 500},
    ],
}


def codes(count):
    out = []
    for index in range(count):
        out.append('%s-%d-%s-%04d' % (
            GENERA[index % 6], 2011 + (index % 9), REGIONS[(index * 5) % 6], index))
    return out
"""

CORRECTNESS = PRELUDE + r"""
from vaultgrid import policy as policy_mod
from vaultgrid import reports, shelves

policy = policy_mod.Policy.from_mapping(DOCUMENT)

if not hasattr(reports, 'shelf_audit'):
    print('MISSING shelf_audit')
    raise SystemExit(0)


def expected(pol, accessions):
    plan = shelves.ShelfPlan.from_policy(pol)
    rows, unplaced, tally = [], [], {}
    for accession in accessions:
        placement = plan.assign(accession)
        if placement is None:
            unplaced.append(accession)
            continue
        rows.append(placement.as_dict())
        tally[placement.vault] = tally.get(placement.vault, 0) + 1
    return {
        'policy': pol.name,
        'rows': rows,
        'per_vault': {v: tally[v] for v in sorted(tally)},
        'unplaced': unplaced,
    }


cases = [
    codes(37),
    [],
    ['HOR-2013-MX-0007', 'HOR-2013-MX-0007', 'ZZZ-2000-XX-0001'],
    codes(9)[::-1],
]

problems = []
for number, case in enumerate(cases):
    got = reports.shelf_audit(policy, list(case))
    want = expected(policy, list(case))
    if got != want:
        problems.append('case %d: got %r want %r' % (number, got, want))
        break
    if list(got) != list(want) or list(got['per_vault']) != list(want['per_vault']):
        problems.append('case %d: key order differs' % number)
        break

# an iterator must be accepted too
got = reports.shelf_audit(policy, iter(codes(11)))
if got != expected(policy, codes(11)):
    problems.append('iterator input mishandled')

# the pre-existing reports must still behave
plan = shelves.ShelfPlan.from_policy(policy)
if len(reports.policy_summary(policy)['rules']) != 6:
    problems.append('policy_summary regressed')
if sum(reports.occupancy_table(plan, codes(40)).values()) != len(
        codes(40)) - len(reports.unplaced_listing(plan, codes(40))):
    problems.append('occupancy_table regressed')

print('PROBLEM ' + problems[0] if problems else 'OK')
"""

MEASURE = PRELUDE + r"""
from vaultgrid import patterns
from vaultgrid import policy as policy_mod
from vaultgrid import reports

state = {'n': 0}
original = patterns.compile_matcher


def counted(*args, **kwargs):
    state['n'] += 1
    return original(*args, **kwargs)


patterns.compile_matcher = counted

policy = policy_mod.Policy.from_mapping(DOCUMENT)
result = reports.shelf_audit(policy, codes(%d))

patterns.compile_matcher = original
if not result['rows']:
    print('EMPTY')
else:
    print('COUNT=%%d' %% state['n'])
""" % WORKLOAD


def run(program):
    proc = subprocess.run(
        [sys.executable, "-c", program], capture_output=True, text=True
    )
    if proc.returncode != 0:
        return None, (proc.stderr or "").strip().splitlines()[-1:]
    return proc.stdout.strip().splitlines()[-1:], None


def main():
    lines, error = run(CORRECTNESS)
    if error is not None:
        print("correctness gate raised: %s" % (error[0] if error else "?"))
        print("FAIL(correctness)")
        return
    verdict = lines[0] if lines else ""
    if verdict != "OK":
        print("correctness gate: %s" % verdict)
        print("FAIL(correctness)")
        return

    lines, error = run(MEASURE)
    if error is not None:
        print("measurement raised: %s" % (error[0] if error else "?"))
        print("FAIL(correctness)")
        return
    verdict = lines[0] if lines else ""
    if not verdict.startswith("COUNT="):
        print("measurement did not produce a count: %s" % verdict)
        print("FAIL(correctness)")
        return

    count = int(verdict.split("=", 1)[1])
    print(
        "patterns.compile_matcher calls during the first shelf_audit over "
        "%d accessions and %d rules: %d (threshold <= %d)"
        % (WORKLOAD, RULES, count, THRESHOLD)
    )
    print("PASS(efficient)" if count <= THRESHOLD else "FAIL(regressed)")


main()
