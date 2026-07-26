"""Compact single-column version of the awareness evidence: what triggered the
first cost-awareness signal. The position/channel detail lives in prose.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

d = json.load(open('data/appendix_forensics/INDEX.json'))
trig = {'code-mirror': 0, 'upstream-recall': 0, 'spontaneous': 0}
for t in d:
    for r in t['tiers'].values():
        if r.get('first_awareness_item') is not None:
            k = r.get('trigger', 'spontaneous')
            trig[k] = trig.get(k, 0) + 1

names = ['mirrored from code\nthe agent had just read',
         'recalled from training\n(the upstream fix)',
         'arose unprompted']
vals = [trig['code-mirror'], trig['upstream-recall'], trig['spontaneous']]
fig, ax = plt.subplots(figsize=(3.4, 1.85))
ax.barh(range(3), vals, color=['#1f5c99', '#7ab3e0', '#dcdcdc'], height=0.6)
for i, v in enumerate(vals):
    ax.text(v + 0.4, i, str(v), va='center', fontsize=9,
            color='#B00020' if v == 0 else '#333333',
            fontweight='bold' if v == 0 else 'normal')
ax.set_yticks(range(3)); ax.set_yticklabels(names, fontsize=7.6)
ax.invert_yaxis(); ax.set_xlim(0, 21)
ax.set_xticks([0, 5, 10, 15, 20]); ax.tick_params(labelsize=7.5)
ax.set_xlabel('trajectories with a detectable signal (n=22)', fontsize=8)
ax.spines[['top', 'right']].set_visible(False)
plt.tight_layout()
plt.savefig('paper/figs/triggers.pdf', bbox_inches='tight')
print('ok')
