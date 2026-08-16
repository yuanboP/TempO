"""Recompute the four-round mining funnel from the candidate records and task trees.

The paper's funnel figure and the mining paragraph in Section 2 both quote these
numbers; run this after any new mining round so the two cannot drift.
"""
import json, glob, os, re

ROUNDS = {
    'round 1': ['commithunt_candidates.jsonl', 'libhunt_candidates.jsonl',
                'perfhunt_candidates.jsonl', 'perfprep_candidates.jsonl',
                'perfprep_candidates_final.jsonl', 'probe_candidates.jsonl'],
    'round 2': ['perfprep_candidates_wave2.jsonl', 'round2_candidates.jsonl'],
    'round 3': ['round3_candidates.jsonl'],
    'round 4': ['r4_candidates.json', 'r4_candidates_filtered.json',
                'manifest_r4_candidates.jsonl'],
    'control': ['ctrl2026_candidates.jsonl'],
}

def load(name):
    """Records from one candidate file. Some .jsonl lines wrap a whole list."""
    path = os.path.join('data', name)
    txt = open(path, errors='ignore').read().strip()
    if not txt:
        return []
    if name.endswith('.json'):
        d = json.loads(txt)
        return d if isinstance(d, list) else [d]
    out = []
    for line in txt.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        out.extend(o if isinstance(o, list) else [o])
    return out

def ident(x):
    """(project, episode) key. Repo url wins over the bare library name."""
    proj = next((str(x[k]) for k in ('repo', '_repo', 'library', '_lib')
                 if isinstance(x.get(k), str) and x[k].strip()), '?')
    m = re.search(r'github\.com/([\w.\-]+/[\w.\-]+)',
                  str(x.get('source_url') or x.get('url') or ''))
    proj = (m.group(1) if m else proj).lower()
    ep = str(x.get('commit_or_pr') or x.get('feature_pr') or x.get('sha')
             or x.get('ref') or x.get('title') or '')[:70]
    return proj, ep

eps, projs, lanes, langs, dates, gross = set(), set(), set(), set(), [], 0
print(f"{'round':10}{'gross':>7}{'distinct':>10}{'projects':>10}{'lanes':>7}")
for rd, files in ROUNDS.items():
    r_eps, r_projs, r_lanes, g = set(), set(), set(), 0
    for f in files:
        for x in load(f):
            g += 1
            p, e = ident(x)
            r_eps.add((p, e)); r_projs.add(p)
            for k in ('lane', '_lane'):
                if x.get(k):
                    r_lanes.add(str(x[k]).strip())
            for k in ('language', 'lang'):
                if x.get(k):
                    langs.add(str(x[k]).strip())
            d = x.get('merged_date')
            if isinstance(d, str) and re.match(r'\d{4}-\d{2}-\d{2}', d):
                dates.append(d[:10])
    eps |= r_eps; projs |= r_projs; lanes |= r_lanes; gross += g
    print(f"{rd:10}{g:7}{len(r_eps):10}{len(r_projs):10}{len(r_lanes):7}")

built = {re.sub(r'/$', '', d).split('/')[-1]
         for d in glob.glob('tasks*/*/') if 'tasks_regrade' not in d}
built = {b for b in built if b.startswith('perfprep-')}

print(f"\n{'TOTAL':10}{gross:7}{len(eps):10}{len(projs):10}{len(lanes):7}")
print(f"tasks containerized: {len(built)}")
print(f"language labels: {len(langs)}")
if dates:
    print(f"merged-commit range: {min(dates)} .. {max(dates)}")

EXPECT = {'gross': 918, 'episodes': 678, 'projects': 433, 'lanes': 43, 'built': 364}
got = {'gross': gross, 'episodes': len(eps), 'projects': len(projs),
       'lanes': len(lanes), 'built': len(built)}
drift = {k: (v, EXPECT[k]) for k, v in got.items() if v != EXPECT[k]}
print('\nDRIFT vs the numbers in the paper:', drift if drift else 'none')
