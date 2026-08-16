"""How large is a regression, in multiples of the budget the engineers' fix clears?

Rot is a verdict, and a verdict says nothing about size. This reads the metric
each oracle prints on a FAIL(regressed) trial and divides it by that oracle's
own budget, so every task is expressed in one unit: times-over-budget. The
budget is the threshold the upstream fix clears with room to spare, so these
ratios understate the gap to the engineers' own solution.
"""
import collections, os, re, json, statistics

# (candidate field, budget field) per task. Both are read from the oracle's own
# final METRIC/verdict line; tasks whose oracle prints no numeric pair are not
# covered and are reported as such rather than estimated.
RULES = {
    'aiohttp-parser-middleware':      ('metric', 'threshold'),
    'conc-result-order':              ('candidate_wait_alloc_bytes', 'threshold_bytes'),
    'crystal-pg-codec-lookup':        ('candidateLookupOperations', 'efficientOperationLimit'),
    'ecto-many-to-many-join-conflict':('metric_join_insert_all_calls', 'threshold'),
    'elysia-nested-multipart':        ('measured_flat_key_dot_splits', 'regression_threshold'),
    'fiber-binding-source-order':     ('metric_cached_bind_all_ns_per_op', 'threshold'),
    'jinja-title-brackets':           ('candidate_re_compile_calls', 'max_efficient_re_compile_calls'),
    'openmetadata-openlineage-symlink-resolution': ('total', 'threshold'),
    'redis-client-unblock':           ('value', 'pass_max_ratio'),
    'refit-null-form-values':         ('measured_reflection_calls', 'threshold'),
    'shapely-split-endpoint':         ('metric_topology_evaluations', 'threshold'),
    'svelte-style-directives':        ('styleMutations', 'maxEfficientStyleMutations'),
    # taskflow gates on two signals; the regression may trip either, so both
    # pairs are listed and the triggering one (the larger ratio) is used.
    'taskflow-task-priorities':       [('candidate_branches', 'threshold_branches'),
                                       ('candidate_batch_push_calls', 'threshold_batch_push_calls')],
}

cells = json.load(open('data/canonical_cell_index.json'))
scored = {row['task'] for row in cells}

def num(text, key):
    m = re.search(r'"?\b' + re.escape(key) + r'"?\s*[=:]\s*"?(-?[\d.]+)', text)
    return float(m.group(1)) if m else None

ratios = {}
for row in cells:
    t = row['task']
    if t not in RULES or row['verdict'] != 'FAIL(regressed)':
        continue
    v = row.get('selected_verifier_path') or row.get('raw_verifier_path')
    if not os.path.exists(v):
        continue
    s = open(v, errors='ignore').read()
    tail = '\n'.join([l for l in s.strip().splitlines() if l.strip()][-8:])
    rule = RULES[t]
    pairs = rule if isinstance(rule, list) else [rule]
    vals = [c / b for ck, bk in pairs
            for c, b in [(num(tail, ck), num(tail, bk))] if c is not None and b]
    if not vals:
        continue
    ratios.setdefault(t, []).append(max(vals))   # the signal that tripped the gate

print(f"{'task':44}{'n':>4}{'median':>10}{'min':>10}{'max':>10}")
out = []
for t, rs in sorted(ratios.items(), key=lambda kv: -statistics.median(kv[1])):
    med = statistics.median(rs)
    out.append({'task': t, 'n': len(rs), 'median': med, 'min': min(rs), 'max': max(rs)})
    print(f"  {t:42}{len(rs):4}{med:9.1f}x{min(rs):9.1f}x{max(rs):9.1f}x")

covered = set(ratios)
rotted = {row['task'] for row in cells if row['verdict'] == 'FAIL(regressed)'}
print(f"\ncovered {len(covered)} of the {len(rotted)} tasks that produced any regression")
print("not covered (oracle prints no numeric pair):", sorted(rotted - covered))
if out:
    meds = [o['median'] for o in out]
    print(f"\nmedian across covered tasks: {statistics.median(meds):.0f}x over budget; "
          f"range {min(meds):.1f}x-{max(meds):.0f}x")
# self-check: a regression is by definition over budget, so any median below 1
# means the wrong field was read for that task.
bad = [o['task'] for o in out if o['median'] < 1]
print('SANITY: medians below 1x (wrong field?):', bad if bad else 'none')
regressed = collections.Counter(
    row['task'] for row in cells if row['verdict'] == 'FAIL(regressed)'
)
too_many = [o['task'] for o in out if o['n'] > regressed[o['task']]]
if too_many:
    raise RuntimeError(f'magnitude rows exceed canonical regressions: {too_many}')
json.dump(out, open('data/rot_magnitude.json', 'w'), indent=1)
