"""Emit Table 1 as one row per distinct model-effort setting.

The tier-as-column layout implied that a model is the unit of comparison. It is
not: the paper's own rank analysis is over model-tier configurations, and the
scaffold differs by provider, so the row has to carry the harness it ran under
or the numbers are not comparable across rows.

Numbers come from data/table_merged_standard.json. Kimi's three tiers used to be
pooled into one row: under the PyPI kimi-cli the effort flag never reached the
model, so they were three replicates of one setting. They now run under Kimi
Code, which passes the tier through (low and max differ 277x in reasoning
characters), so they are three real settings and get a row each. Harness names
come from trajectories; version details stay in the released run metadata.

Writes paper/table1.tex, \\input by the paper.
"""
import json, collections, os

CANON = os.environ.get('CANON', 'data/table_merged_standard.json')
TIER = {'low': 'Low', 'medium': 'Med', 'high': 'High', 'xhigh': 'xHigh',
        'ultra': 'Ultra', 'max': 'Max', 'default': '--',
        'thinking_off': 'Off'}
ORDER = ['low', 'medium', 'high', 'xhigh', 'ultra', 'max', 'default']

harness_meta = collections.defaultdict(set)
for cell in json.load(open('data/canonical_cell_index.json')):
    key = (cell['model'], cell['tier'])
    try:
        a = (json.load(open(f"{cell['trial_path']}/agent/trajectory.json"))
             .get('agent') or {})
    except (OSError, ValueError):
        continue
    if a.get('name'):
        harness_meta[key].add((a['name'], a.get('version', '?')))
harness = {}
for key, vals in harness_meta.items():
    names = sorted({name for name, _ in vals})
    versions = sorted({version for _, version in vals
                       if version not in (None, '?', 'unknown')})
    version = '/'.join(versions) if versions else '?'
    if len(versions) > 1:
        prefix = os.path.commonprefix(versions).rsplit('.', 1)[0] + '.'
        if all(v.startswith(prefix) for v in versions):
            version = prefix + '/'.join(v[len(prefix):] for v in versions)
    harness[key] = ('/'.join(names), version)

SHOW = {'claude-code': 'Claude Code', 'codex': 'Codex CLI',
        'grok-cli': 'Grok Build',
        'grok-oauth': 'Grok Build',
        'kimi-cli': 'Kimi CLI', 'terminus-2': 'Terminus-2'}

FALLBACK = {'Kimi-K3': 'Kimi Code'}


def fmt_harness(h, fallback):
    if not h:
        return fallback
    return SHOW.get(h[0], h[0])

rows = json.load(open(CANON))
rows.sort(key=lambda r: (r['model'] != 'Grok-4.5', r['model'],
                         ORDER.index(r['tier']) if r['tier'] in ORDER else 9))
# Grok-4.5 was reported apart while its only trials predated the oracle audit.
# The 24-task reruns are post-audit under the repaired oracles, so it now sits
# in the main body like every other model.
main = list(rows)
main.sort(key=lambda r: -r['wss'])

def band(rot):
    return 12 if rot < .45 else (30 if rot < .60 else 52)

out = []
for r in main:
    P, R, C, n = r['P'], r['R'], r['C'], r['n']
    rot = R / (P + R) if P + R else float('nan')
    h = harness.get((r['model'], r['tier']))
    # Kimi Code writes its own stream-json log, not harbor's trajectory.json, so
    # the harness never appears in the index and has to be named statically.
    hs = fmt_harness(h, FALLBACK.get(r['model'], '--'))
    out.append(f"{r['model']} & {TIER[r['tier']]} & \\tiny {hs} & "
               f"{(P+R)/n:.2f} & \\rotcell{{{band(rot)}}}{{{rot*100:.0f}\\%}} & "
               f"{r['wss']:.2f} & {n} \\\\")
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
\caption{One row per distinct model--effort setting, ordered by WSS. \emph{Pass}
is the share of trials functionally correct; \emph{Rot} the share of those with
a cost gap, shaded in three coarse bands ($<$45\%, 45--59\%, $\ge$60\%); WSS
grants half credit to functionally correct cost-gap solutions. Kimi's three
tiers are reported separately and are not part of the paired effort analysis.}
\label{tab:main}
\end{table}
"""
# the whole environment, so branches \input it at document level: \input
# inside a tabular turns the file's trailing newline into a phantom row and
# booktabs then reports a misplaced \noalign
open('paper/table1.tex', 'w').write(HEAD + '\n'.join(out) + '\n' + FOOT)
print(f'wrote paper/table1.tex: {len(main)} configurations')
miss = [
    k for k in {(r['model'], r['tier']) for r in main}
    if k not in harness
    and k[0] not in FALLBACK
]
print('configurations with no harness metadata:', miss or 'none')
