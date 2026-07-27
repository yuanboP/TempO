"""Cost against score, one polyline per model through its reasoning tiers.

RQ3 argues that scaling reasoning does not buy the unstated constraint. The
cost axis says it more legibly than tier labels do: across a 26x spread in the
price of one sweep, neither score moves detectably -- Spearman +0.03 (p=0.90)
against pass rate and +0.41 (p=0.07) against WSS, over 21 configurations.

Titles state that, not something stronger. An earlier draft of this figure
asserted "spending buys functional correctness" in panel (a); the data says the
opposite, and the check that caught it is the correlation printed on the panel.

Scores come from the artifacts via scripts/matrix.py, not from the hand-kept
scoreboard, which is missing two configurations that did run (Claude Fable 5
xHigh and GPT-5.6 Sol high). Cost is each configuration's own reported spend,
normalised to one pass over the 13 headline tasks because some configurations
were run twice.
"""
import sys, glob, os, json, collections
sys.path.insert(0, 'scripts')
import matrix as M
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

TASKS = M.load_tasks()[:13]
ORDER = ['medium', 'high', 'xhigh', 'ultra', 'max']
FAM = {'GPT-5.6 Sol': '#1f5c99', 'GPT-5.6 Terra': '#4a90c4', 'GPT-5.6 Luna': '#89bcdc',
       'Claude Fable 5': '#8c3b13', 'Claude Opus 5': '#c76a2e',
       'Claude Sonnet 5': '#e5a56b', 'Claude Opus 4.8': '#b0b0b0'}
MARK = {'medium': 'o', 'high': 's', 'xhigh': '^', 'ultra': 'D', 'max': 'v'}


def collect():
    cost = collections.defaultdict(float)
    ntr = collections.Counter()
    for td in glob.glob('jobs/*/perfprep-*__*'):
        if any(b in td for b in M.BAD_JOBS) or td.split('/')[1] not in M.SCORING:
            continue
        cfg = td + '/config.json'
        if not os.path.exists(cfg):
            continue
        try:
            c = json.load(open(cfg))
        except Exception:
            continue
        ag = c.get('agent') or {}
        m = M.NAME.get(ag.get('model_name'))
        ti = (ag.get('kwargs') or {}).get('reasoning_effort') or 'default'
        ta = M.canon(os.path.basename(td).split('__')[0], TASKS)
        if not (m and ta):
            continue
        tj = td + '/agent/trajectory.json'
        if not os.path.exists(tj):
            continue
        try:
            v = (json.load(open(tj)).get('final_metrics') or {}).get('total_cost_usd')
        except Exception:
            v = None
        if v:
            cost[(m, ti)] += v
            ntr[(m, ti)] += 1
    return cost, ntr


if __name__ == '__main__':
    cost, ntr = collect()
    cell = dict(M.build(M.load_tasks()))
    rank = {'C': 0, 'R': 1, 'P': 2}
    rows = []
    for (m, ti), tot in cost.items():
        c = collections.Counter()
        for task in TASKS:
            cc = cell.get((m, ti, task))
            if cc:
                c[max(cc, key=lambda k: rank[k])] += 1
        n = sum(c.values())
        if n < 10 or ti not in ORDER:
            continue
        P, R = c['P'], c['R']
        rows.append({'model': m, 'tier': ti, 'cost': tot / ntr[(m, ti)] * 13,
                     'wss': (P + .5 * R) / n, 'pass': (P + R) / n,
                     'rot': R / (P + R) if P + R else float('nan'), 'n': n})
    json.dump(rows, open('data/cost_vs_score.json', 'w'), indent=1)

    def spearman(xs, ys):
        def rk(v):
            s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
            for p_, i in enumerate(s): r[i] = p_
            return r
        x, y = rk(xs), rk(ys); n_ = len(xs)
        return 1 - 6 * sum((a - b) ** 2 for a, b in zip(x, y)) / (n_ * (n_ * n_ - 1))

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5), sharex=True)
    for ax, key, lab in [(axes[0], 'pass', 'pass rate (any correct solution)'),
                         (axes[1], 'wss', 'WSS (cost contract enforced)')]:
        by = collections.defaultdict(list)
        for r in rows:
            by[r['model']].append(r)
        for mdl, rs in by.items():
            rs = sorted(rs, key=lambda r: r['cost'])
            ax.plot([r['cost'] for r in rs], [r[key] for r in rs], '-',
                    color=FAM.get(mdl, '#888'), lw=1.1, zorder=2)
            for r in rs:
                ax.plot(r['cost'], r[key], MARK.get(r['tier'], 'o'),
                        color=FAM.get(mdl, '#888'), ms=4, zorder=3)
        ax.set_xscale('log')
        ax.set_xticks([3, 10, 30, 75])
        ax.get_xaxis().set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda v, _: f'${v:.0f}'))
        ax.get_xaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel('cost of one 13-task sweep (log)', fontsize=6.8)
        ax.set_ylabel(lab, fontsize=6.8)
        ax.tick_params(labelsize=6)
        ax.spines[['top', 'right']].set_visible(False)
        rho = spearman([r['cost'] for r in rows], [r[key] for r in rows])
        ax.text(.97, .05, f'$\\rho={rho:+.2f}$', transform=ax.transAxes,
                ha='right', fontsize=6.4, color='#555')
    axes[0].set_title('(a) pass rate is flat in cost  ($p{=}0.90$)',
                      fontsize=7.4, loc='left')
    axes[1].set_title('(b) so is the contract-aware score  ($p{=}0.07$)',
                      fontsize=7.4, loc='left')
    handles = [plt.Line2D([], [], color=c, lw=1.6, label=m) for m, c in FAM.items()
               if any(r['model'] == m for r in rows)]
    fig.legend(handles=handles, loc='lower center', ncol=4, frameon=False,
               fontsize=6.2, bbox_to_anchor=(.5, -.13))
    plt.tight_layout(pad=.3, w_pad=1.8)
    plt.savefig('paper/figs/cost.pdf', bbox_inches='tight')
    print(f'wrote paper/figs/cost.pdf over {len(rows)} configurations')
    for r in sorted(rows, key=lambda r: r['cost']):
        print(f"  {r['model']:18}{r['tier']:8} ${r['cost']:6.0f}  pass {r['pass']:.2f}  "
              f"WSS {r['wss']:.2f}  n={r['n']}")
