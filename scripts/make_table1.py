"""Emit Table 1 as one row per model-tier configuration.

The tier-as-column layout implied that a model is the unit of comparison. It is
not: the paper's own rank analysis is over model-tier configurations, and the
scaffold differs by provider, so the row has to carry the harness it ran under
or the numbers are not comparable across rows.

Numbers come from data/table_final_standard.json (the canonical scoreboard, so
this cannot drift from the rest of the paper); the harness name and version are
read out of each run's own trajectory.json.

Writes paper/table1_rows.tex, \\input by the branches.
"""
import json, glob, collections

CANON = 'data/table_final_standard.json'
TIER = {'medium': 'Med', 'high': 'High', 'xhigh': 'xHigh', 'ultra': 'Ultra',
        'max': 'Max', 'default': '--'}
ORDER = ['medium', 'high', 'xhigh', 'ultra', 'max', 'default']

# job name -> (model, tier), same mapping the cell grid uses
MODEL = [('sol', 'GPT-5.6 Sol'), ('terra', 'GPT-5.6 Terra'), ('luna', 'GPT-5.6 Luna'),
         ('fable5', 'Claude Fable 5'), ('opus5', 'Claude Opus 5'),
         ('opus48', 'Claude Opus 4.8'), ('sonnet5', 'Claude Sonnet 5'),
         ('grok', 'Grok-4.5')]
TIERTOK = [('ultra', 'ultra'), ('xhigh', 'xhigh'), ('max', 'max'),
           ('med', 'medium'), ('high', 'high')]

harness = {}
for tj in glob.glob('jobs/*/perfprep-*__*/agent/trajectory.json'):
    job = tj.split('/')[1]
    j = job.lower()
    # search, not startswith: refill jobs are named fill-luna-high, so the
    # model token is not at the front
    m = next((v for k, v in MODEL if k in j), None)
    t = next((v for k, v in TIERTOK if k in j), None)
    if not m:
        continue
    key = (m, t or 'default')
    if key in harness:
        continue
    try:
        a = (json.load(open(tj)).get('agent') or {})
    except Exception:
        continue
    if a.get('name'):
        harness[key] = (a['name'], a.get('version', '?'))

SHOW = {'claude-code': 'Claude Code', 'codex': 'Codex CLI',
        'grok-cli': 'Grok CLI', 'terminus-2': 'Terminus-2'}

rows = json.load(open(CANON))
rows.sort(key=lambda r: (r['model'] != 'Grok-4.5', r['model'],
                         ORDER.index(r['tier']) if r['tier'] in ORDER else 9))
main = [r for r in rows if r['model'] != 'Grok-4.5']
grok = [r for r in rows if r['model'] == 'Grok-4.5']
main.sort(key=lambda r: -r['wss'])

def band(rot):
    return 12 if rot < .45 else (30 if rot < .60 else 52)

out = []
prev = None
for r in main:
    P, R, C, n = r['P'], r['R'], r['C'], r['n']
    rot = R / (P + R) if P + R else float('nan')
    h = harness.get((r['model'], r['tier']))
    hs = f'{SHOW.get(h[0], h[0])} {h[1]}' if h else '--'
    name = r['model'] if r['model'] != prev else ''
    prev = r['model']
    out.append(f"{r['model']} & {TIER[r['tier']]} & \\tiny {hs} & "
               f"{(P+R)/n:.2f} & \\rotcell{{{band(rot)}}}{{{rot*100:.0f}\\%}} & "
               f"{r['wss']:.2f} & {n} \\\\")
out.append('\\midrule')
out.append('\\multicolumn{7}{@{}l}{\\footnotesize\\emph{Reported separately---'
           'not re-adjudicated under the repaired oracles:}} \\\\')
for r in grok:
    P, R, n = r['P'], r['R'], r['n']
    rot = R / (P + R) if P + R else float('nan')
    h = harness.get((r['model'], r['tier'])) or harness.get((r['model'], 'default'))
    hs = f'{SHOW.get(h[0], h[0])} {h[1]}' if h else 'Grok CLI'
    out.append(f"Grok-4.5$^{{\\ddagger}}$ & {TIER.get(r['tier'], r['tier'])} & \\tiny {hs} & "
               f"{(P+R)/n:.2f} & {rot*100:.0f}\\% & {r['wss']:.2f} & {n} \\\\")

# no trailing newline: \input inside a tabular turns one into a phantom
# row and booktabs then reports a misplaced \noalign
HEAD = r"""\begin{table}[tb]
\centering
\footnotesize
\setlength{\tabcolsep}{3.2pt}%
\begin{tabular}{@{}llrrrrr@{}}
\toprule
Model & Tier & Harness & Pass & Rot & WSS & $N$ \\
\midrule
"""
FOOT = r"""\bottomrule
\end{tabular}
\caption{One row per model--tier configuration, ordered by WSS. \emph{Pass}
is the share of trials functionally correct; \emph{Rot} the share of those
regressed, shaded in three coarse bands so noise does not read as a ranking;
WSS grants half credit to correct-but-regressed solutions. The harness column
is why rows are not freely comparable: each provider's models run under that
provider's own CLI, so scaffold differences are confounded with model
differences. $^{\ddagger}$predates the oracle audit and is excluded from every
range quoted here; its two effort tiers score identically because the CLI does
not pass the setting through, and its third row is a different harness
entirely. $^\dagger$previous-generation Opus.}
\label{tab:main}
\end{table}
"""
# the whole environment, so branches \input it at document level: \input
# inside a tabular turns the file's trailing newline into a phantom row and
# booktabs then reports a misplaced \noalign
open('paper/table1.tex', 'w').write(HEAD + '\n'.join(out) + '\n' + FOOT)
print(f'wrote paper/table1.tex: {len(main)} configurations + '
      f'{len(grok)} reported separately')
miss = [k for k in {(r['model'], r['tier']) for r in main} if k not in harness]
print('configurations with no harness metadata:', miss or 'none')
