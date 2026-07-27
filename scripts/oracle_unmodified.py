"""Which tasks' oracles were never touched by the E1--E6 repair.

The epoch rule discards any verdict graded before the oracle boundary, because
a repaired grader must not be mixed with an unrepaired one. For a task whose
oracle was never repaired that rule throws away good data: vue-stable-scoped-\
slots was already exempted by hand for exactly this reason.

Repair left a trace on disk every time -- a promoted `*_v2.*` oracle and a
`*.bak*` of the original. A task with neither was never repaired, so its
pre-boundary verdicts are still adjudicated by the oracle in use today.
Deriving the exemption from that trace is safer than maintaining a list.
"""
import glob, os


def unmodified(task_dir):
    tests = os.path.join(task_dir, 'tests')
    if not os.path.isdir(tests):
        return None
    names = os.listdir(tests)
    repaired = any('_v2.' in n for n in names) or any('.bak' in n for n in names)
    return not repaired


if __name__ == '__main__':
    rows = []
    for d in sorted(glob.glob('tasks/perfprep-*')):
        u = unmodified(d)
        if u is None:
            continue
        rows.append((os.path.basename(d).replace('perfprep-', ''), u))
    keep = [t for t, u in rows if u]
    print(f'{len(rows)} tasks inspected; {len(keep)} have no repair trace '
          f'(pre-boundary verdicts remain valid)\n')
    for t, u in rows:
        if not u:
            print(f'  repaired      {t}')
    print()
    for t in keep:
        print(f'  never touched {t}')
