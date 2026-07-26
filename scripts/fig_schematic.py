"""Figure 1: what a task is and how it is graded, placed before any prose about
the construct.

Single column. The wide version cost a full-width float (~half a page in AAAI
two-column) for four boxes; the flow reads top-to-bottom just as well, and the
page budget is the binding constraint on this paper.
"""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

fig, ax = plt.subplots(figsize=(3.35, 2.75))
ax.set_xlim(0, 100); ax.set_ylim(0, 118); ax.axis('off')

def box(x, y, w, h, title, body, fc, ec, ts=7.4, bs=6.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.8',
                                fc=fc, ec=ec, lw=1.0))
    ax.text(x + w / 2, y + h - 2.6, title, ha='center', va='top',
            fontsize=ts, fontweight='bold')
    ax.text(x + w / 2, y + h - 8.0, body, ha='center', va='top',
            fontsize=bs, color='#333333', linespacing=1.4)

def arrow(x1, y1, x2, y2, label='', dx=2.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>',
                                 mutation_scale=9, color='#555555', lw=1.0))
    if label:
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2, label, ha='left',
                va='center', fontsize=6.0, color='#555555', style='italic')

box(4, 91, 92, 28, 'Task from real history',
    'repository at the parent commit $y_0$\n'
    '+ a feature request $x$ written with\nno mention of performance',
    '#eef4fb', '#7aa6d0')
box(4, 72, 92, 15, 'Agent',
    'full tool access; sees only $y_0$ and $x$', '#f7f7f7', '#aaaaaa')
box(4, 38, 92, 26, 'Hidden oracle $\\Omega$',
    'counts one cost event (invocations,\nrequests, renders, allocations),\n'
    'calibrated so $y^\\star$ clears it with margin',
    '#fdf1e6', '#e0a45c')
box(4, -4, 92, 20, 'Upstream fix $y^\\star$',
    'what the engineers merged:\nreuses an existing mechanism',
    '#f3f0fa', '#9b8ec4')

arrow(50, 91, 50, 87, 'implements')
arrow(50, 72, 50, 65)
arrow(93, 16, 93, 37, 'calibrates', dx=-30)
ax.text(34, 21, 'never shown to the agent', ha='center', fontsize=6.2,
        color='#b03a3a', style='italic')

# verdicts on their own line, below the oracle rather than across it
for i, (lab, col) in enumerate([('Pass (efficient)', '#1f5c99'),
                                ('Fail (regressed)', '#e08a2e'),
                                ('Fail (incorrect)', '#999999')]):
    ax.text(1 + i * 30, 31, ('→ ' if i == 0 else '') + lab, fontsize=5.9,
            color=col, va='center',
            fontweight='bold' if i == 1 else 'normal')

ax.set_ylim(-6, 121)
plt.tight_layout(pad=.2)
plt.savefig('paper/figs/schematic.pdf', bbox_inches='tight')
print('wrote paper/figs/schematic.pdf (single column)')
