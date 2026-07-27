"""The admission funnel, at column width.

Replaces the paragraph that recited the same six numbers. Quality here is bought
by attrition, and the shape of the attrition is the argument: the last gate is
not "could we build it" but "is the constraint actually hidden", which is what
makes the benchmark measure the thing it claims to.

Labels sit outside the bars: centred captions inside a funnel stop fitting as
soon as the funnel narrows, which is exactly where the interesting stages are.
"""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

STAGES = [
    ('repositories surveyed', 2000, '2,000'),
    ('qualifying episodes', 200, '~200'),
    ('episodes specified', 250, '250+'),
    ('built + calibrated', 80, '~80'),
    ('admitted', 41, '41'),
    ('scored headline set', 13, '13'),
]
GATES = ['history mining', 'episode spec', 'build + calibration',
         'adversarial audit', 'discriminativeness']

fig, ax = plt.subplots(figsize=(3.35, 1.85))
n = len(STAGES)
# log width: 2,000 to 13 is two orders of magnitude and a linear scale would
# make every stage after the first invisible
import math
mx = math.log10(2000)
for i, (lab, v, txt) in enumerate(STAGES):
    y = n - i - 1
    w = math.log10(v) / mx
    ax.barh(y, w, height=.62, color=plt.cm.Blues(0.30 + 0.11 * i), zorder=3)
    ax.text(w + .015, y, txt, va='center', fontsize=5.6, color='#333333')
    if i < len(GATES):
        ax.text(0.005, y - .52, GATES[i], va='center', fontsize=4.7,
                color='#888888', style='italic')

ax.set_yticks(range(n))
ax.set_yticklabels([s[0] for s in STAGES][::-1], fontsize=5.8)
ax.set_xlim(0, 1.16); ax.set_ylim(-.62, n - .35)
ax.set_xticks([])
ax.tick_params(axis='y', length=0)
ax.spines[['top', 'right', 'bottom', 'left']].set_visible(False)
plt.tight_layout(pad=.15)
plt.savefig('paper/figs/funnel.pdf', bbox_inches='tight')
print('wrote paper/figs/funnel.pdf')
