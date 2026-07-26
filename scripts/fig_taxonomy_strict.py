"""Failure-mode taxonomy, restricted to trajectories graded Fail(regressed).

The taxonomy asks why a WORKING solution rots, so a functionally broken
trajectory is out of frame. Writes taxonomy_strict.pdf for the v9 branch.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

import sys
sys.path.insert(0, 'scripts')
_ns = {}
exec(open('scripts/recode_frame_repaired.py').read().split('prim =')[0], _ns)
_verdicts = _ns['verdicts']
kept = [r for r in json.load(open('data/f_taxonomy_repaired.json'))['kept']
        if set(_verdicts(r['task'], r['tier'])) == {'FAIL(regressed)'}]
sec = {}
for f in ['data/second_coding_A.json', 'data/second_coding_B.json']:
    for r in json.load(open(f)):
        sec[(r['task'], r['tier'])] = r['code']
prim = [r['code'] for r in kept]
blind = [sec[(r['task'], r['tier'])] for r in kept if (r['task'], r['tier']) in sec]

LAB = {'F1': 'F1  never retrieved', 'F2': 'F2  read, not connected',
       'F3': 'F3  reuse rejected', 'F4': 'F4  intention dropped'}
COL = {'F1': '#9e9e9e', 'F2': '#1f5c99', 'F3': '#3d7ebf', 'F4': '#7ab3e0'}
order = ['F1', 'F2', 'F3', 'F4']

fig, ax = plt.subplots(figsize=(6.4, 1.95))
for row, (name, codes) in enumerate([('first coding', prim), ('blind re-coding', blind)]):
    left = 0
    for c in order:
        v = codes.count(c)
        if not v:
            continue
        ax.barh(row, v, left=left, color=COL[c], height=0.5,
                edgecolor='white', linewidth=1.2)
        ax.text(left + v / 2, row, str(v), ha='center', va='center',
                fontsize=8.5, color='white')
        left += v
    ax.text(left + 0.4, row, f'{100*(len(codes)-codes.count("F1"))/len(codes):.0f}% seen but not used',
            va='center', fontsize=8, color='#333333')

ax.axvline(prim.count('F1'), color='#b03a3a', lw=1.3, ls='--', zorder=5)
ax.set_yticks([0, 1]); ax.set_yticklabels(['first coding', 'blind re-coding'], fontsize=8.5)
ax.set_xlim(0, 19); ax.set_xticks([])
ax.set_xlabel(f'regressed trajectories (n={len(kept)})', fontsize=8.5)
ax.spines[['top', 'right', 'left', 'bottom']].set_visible(False)
handles = [plt.Rectangle((0, 0), 1, 1, color=COL[c]) for c in order]
ax.legend(handles, [LAB[c] for c in order], fontsize=7.4, frameon=False,
          ncol=4, loc='upper center', bbox_to_anchor=(0.42, -0.32), handlelength=1.1)
plt.tight_layout()
plt.savefig('paper/figs/taxonomy_strict.pdf', bbox_inches='tight')
print('ok')
