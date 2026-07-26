import json, statistics
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

d = json.load(open('data/appendix_forensics/INDEX.json'))
TIERS = ['medium', 'xhigh', 'max']
LBL = {'medium': 'Medium', 'xhigh': 'xHigh', 'max': 'Max'}
fig, axes = plt.subplots(1, 2, figsize=(7.8, 3.05), gridspec_kw={'width_ratios': [1.5, 1]})

# LEFT: first-awareness position per trajectory, by tier (blind trials at the "never" band)
ax = axes[0]
colors = {'reasoning': '#0072B2', 'command': '#E69F00', 'message': '#009E73'}
for i, tier in enumerate(TIERS):
    ys, xs, cs = [], [], []
    blind = 0
    for t in d:
        r = t['tiers'].get(tier)
        if not r: continue
        f = r.get('first_awareness_frac')
        if f is None:
            blind += 1
        else:
            xs.append(f); ys.append(i + (len(xs) % 5 - 2) * 0.055)
            cs.append(colors.get(r.get('first_channel'), '#888888'))
    ax.scatter(xs, ys, c=cs, s=34, zorder=3, edgecolors='white', linewidths=0.6)
    if xs:
        m = statistics.median(xs)
        ax.plot([m, m], [i - 0.28, i + 0.28], color='#333333', lw=2, zorder=4)
        ax.text(m, i + 0.34, f'med {m:.0%}', fontsize=7, ha='center', color='#333333')
    ax.text(1.04, i, f'{15-blind} of 15 aware', fontsize=8, va='center',
            color='#555555')
ax.set_yticks(range(len(TIERS))); ax.set_yticklabels([LBL[t] for t in TIERS], fontsize=9)
ax.set_xlim(-0.03, 1.02); ax.set_ylim(-0.6, len(TIERS) - 0.4)
ax.set_xticks([0, .25, .5, .75, 1.0])
ax.set_xticklabels(['start', '25%', '50%', '75%', 'end'], fontsize=8)
ax.set_xlim(-0.03, 1.30)
ax.set_xlabel('position of first cost-awareness signal in trajectory', fontsize=8.5)
ax.spines[['top', 'right']].set_visible(False)
hs = [plt.Line2D([], [], marker='o', ls='', color=c, label=l, markersize=5)
      for l, c in [('reasoning title', colors['reasoning']),
                   ('command argument', colors['command']),
                   ('message', colors['message'])]]
ax.legend(handles=hs, fontsize=7, frameon=False, loc='upper center',
          bbox_to_anchor=(0.45, -0.28), ncol=3, handletextpad=0.2, columnspacing=1.2)

# RIGHT: trigger of the first signal (all aware trajectories pooled)
ax = axes[1]
trig = {'code-mirror': 0, 'upstream-recall': 0, 'spontaneous': 0}
for t in d:
    for r in t['tiers'].values():
        if r.get('first_awareness_item') is not None:
            trig[r.get('trigger', 'spontaneous')] = trig.get(r.get('trigger', 'spontaneous'), 0) + 1
names = ['mirrored from\njust-read code', 'recalled upstream\nfix', 'arose unprompted']
vals = [trig['code-mirror'], trig['upstream-recall'], trig['spontaneous']]
bars = ax.barh(range(3), vals, color=['#0072B2', '#56B4E9', '#CCCCCC'], height=0.6)
for i, v in enumerate(vals):
    ax.text(v + 0.35, i, str(v), va='center', fontsize=9,
            color='#B00020' if v == 0 else '#333333',
            fontweight='bold' if v == 0 else 'normal')
ax.set_yticks(range(3)); ax.set_yticklabels(names, fontsize=8)
ax.invert_yaxis(); ax.set_xlim(0, 21)
ax.set_xlabel('aware trajectories (n=22)', fontsize=8.5)
ax.spines[['top', 'right']].set_visible(False)
ax.set_xticks([0, 5, 10, 15, 20]); ax.tick_params(labelsize=8)

plt.tight_layout(w_pad=1.6)
plt.savefig('paper/figs/awareness_panel.pdf', bbox_inches='tight')
print('ok')
