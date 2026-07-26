import json, os, glob, re, shutil, collections
e7 = json.load(open('data/r4_e7_clean.json'))
grad = set(json.load(open('data/r4_graduated.json')))
# a calibration-confirmed task is definitively good even if the static E7 string
# check missed it (compiled-lang oracles construct verdicts non-literally)
e7 = sorted(set(e7) | {g for g in grad if os.path.isdir(f'tasks_r4/{g}')})
def lang(base):
    t = open(f'tasks_r4/{base}/task.toml', errors='replace').read()
    m = re.search(r'tags = \["([a-z+#]+)"', t)
    return m.group(1) if m else '?'
LIGHT = {'python','javascript','typescript','go','ruby','php','elixir'}
confirmed = [b for b in e7 if b in grad]
rest = [b for b in e7 if b not in grad]
light_rest = collections.defaultdict(list); heavy_rest = collections.defaultdict(list)
for b in rest:
    (light_rest if lang(b) in LIGHT else heavy_rest)[lang(b)].append(b)
picked = list(confirmed)
def drain(pools):
    active = True
    while active and len(picked) < 50:
        active = False
        for L in list(pools):
            if pools[L]:
                picked.append(pools[L].pop(0)); active = True
                if len(picked) >= 50: return
drain(light_rest); drain(heavy_rest)
picked = picked[:50]
OUT = 'tasks_r4_final'
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
summ = []
for b in picked:
    shutil.copytree(f'tasks_r4/{b}', f'{OUT}/{b}')
    summ.append({'task': b, 'language': lang(b),
                 'calibration': 'confirmed' if b in grad else 'e7-clean-pending'})
bylang = collections.Counter(s['language'] for s in summ)
nconf = sum(1 for s in summ if s['calibration'] == 'confirmed')
json.dump({'n': len(summ), 'confirmed': nconf, 'by_language': dict(bylang), 'tasks': summ},
          open('data/r4_final_summary.json', 'w'), indent=1)
print(f'PACKAGED {len(summ)} R4 tasks -> {OUT}/')
print(f'  calibration-confirmed: {nconf}')
print(f'  e7-clean pending confirmation: {len(summ)-nconf}')
print('  by language:', dict(bylang))
