"""How big is a cost gap? One task per row, in multiples of the cost budget.

A verdict says a solution exceeded the budget; it does not say by how much. Drawn as
stems anchored at the budget rather than bars: on a log axis a bar's length
measures distance from an arbitrary axis limit, while a stem from 1x measures
the thing the reader wants, how far past the budget the solution landed.
"""
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

REG, DARK, GREY = '#f0a04b', '#b26a10', '#9a9a9a'
SHORT = {'openmetadata-openlineage-symlink-resolution': 'openmetadata-symlink',
         'ecto-many-to-many-join-conflict': 'ecto-m2m-join',
         'aiohttp-parser-middleware': 'aiohttp-middleware'}

rows = sorted(json.load(open('data/rot_magnitude.json')), key=lambda r: r['median'])
fmt = lambda v: f'{v:.1f}$\\times$' if v < 10 else f'{v:.0f}$\\times$'

fig, ax = plt.subplots(figsize=(3.35, 2.55))
ax.set_xscale('log')
for x in (10, 100):
    ax.axvline(x, color='#ececec', lw=.6, zorder=1)
ax.axvline(1, color='#555', lw=1.0, zorder=2)

for i, r in enumerate(rows):
    med, mx = r['median'], r['max']
    if mx > med * 1.05:                                  # worst trial, if it differs
        ax.plot([med, mx], [i, i], color=GREY, lw=.8, zorder=3)
        ax.plot([mx, mx], [i - .16, i + .16], color=GREY, lw=.8, zorder=3)
    ax.plot([1, med], [i, i], color=REG, lw=2.6, solid_capstyle='butt', zorder=4)
    ax.plot([med], [i], 'o', color=DARK, ms=3.0, zorder=5)
    ax.text(max(med, mx) * 1.35, i, fmt(med), va='center', fontsize=5.6, color='#333', zorder=6)

ax.text(1.12, len(rows) - .35, 'budget', fontsize=5.4, color='#555')
ax.set_xlim(.92, 140)
ax.set_ylim(-.8, len(rows) - .2)
ax.set_xticks([1, 10, 100])
ax.set_xticklabels(['1$\\times$', '10$\\times$', '100$\\times$'], fontsize=6)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([SHORT.get(r['task'], r['task']) for r in rows], fontsize=5.4)
ax.set_xlabel('cost of a cost-gap solution, in multiples of the budget', fontsize=6.5)
ax.spines[['top', 'right', 'left']].set_visible(False)
ax.tick_params(axis='y', length=0)
plt.tight_layout(pad=.3)
plt.savefig('paper/figs/magnitude.pdf', bbox_inches='tight')
print(f'wrote paper/figs/magnitude.pdf ({len(rows)} tasks)')
