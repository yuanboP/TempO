"""Regenerate paper/table1.tex from the canonical scoreboard.

Table 1 was hand-maintained, which is why it kept drifting: after the pool was
repooled the file still carried a single pooled Kimi row long after the harness
fix gave Kimi three real tiers. Generating it removes that failure mode -- the
table cannot disagree with data/table_merged_standard.json because it is
derived from it.

Harness strings are declared here rather than read from the job configs: they
carry CLI versions that no artifact records in one place, and they are the one
column a reader uses to judge which rows are comparable.

Run: python3 scripts/build_table1.py
"""
import json

CANON = 'data/table_merged_standard.json'
OUT = 'paper/table1.tex'

# model -> harness label. AAAI forbids \tiny, so the column is \scriptsize.
# Names only. Versions (Codex CLI 0.145.0, Claude Code 2.1.218-220, Grok Build
# 0.2.112, Kimi Code npm) are recorded per trial in the released job configs;
# in the table they cost a wide column and add nothing a reader acts on.
HARNESS = {
    'GPT-5.6 Sol': 'Codex CLI',
    'GPT-5.6 Terra': 'Codex CLI',
    'GPT-5.6 Luna': 'Codex CLI',
    'Claude Opus 5': 'Claude Code',
    'Claude Fable 5': 'Claude Code',
    'Claude Sonnet 5': 'Claude Code',
    'Grok-4.5': 'Grok Build',
    'Kimi-K3': 'Kimi Code',
}
TIER = {'low': 'Low', 'medium': 'Med', 'high': 'High',
        'xhigh': 'xHigh', 'ultra': 'Ultra', 'max': 'Max'}

CAPTION = r"""\caption{One row per distinct model--effort setting, ordered by WSS. \emph{Pass}
is the share of trials functionally correct; \emph{Rot} the share of those
with a cost gap, shaded in three coarse bands so noise does not read as a
ranking; WSS grants half credit to functionally correct cost-gap solutions.
Every cell is one run per task: where a setting was re-run after its scaffold's
search tool was switched off, only the search-disabled run is scored, so no
verdict here is the better of two attempts. The harness column is why rows are
not freely comparable: each provider's models run under that provider's own
CLI, so scaffold differences are confounded with model differences.}"""


def shade(rot):
    """Three coarse bands, so a two-point gap cannot read as a ranking."""
    return 12 if rot < 0.5 else (30 if rot < 0.66 else 52)


rows = sorted(json.load(open(CANON)), key=lambda r: -r['wss'])
body = []
for r in rows:
    correct = r['P'] + r['R']
    rot = r['R'] / correct if correct else 0.0
    body.append(
        f"{r['model']} & {TIER.get(r['tier'], r['tier'])} & "
        f"\\scriptsize {HARNESS.get(r['model'], '--')} & "
        f"{correct / r['n']:.2f} & \\rotcell{{{shade(rot)}}}{{{rot * 100:.0f}\\%}} & "
        f"{r['wss']:.2f} & {r['n']} \\\\")

open(OUT, 'w').write(
    '\\begin{table}[tb]\n\\centering\n\\footnotesize\n'
    '\\setlength{\\tabcolsep}{3.2pt}%\n'
    '\\begin{tabular}{@{}llrrrrr@{}}\n\\toprule\n'
    'Model & Tier & Harness & Pass & Rot & WSS & $N$ \\\\\n\\midrule\n'
    + '\n'.join(body)
    + '\n\\bottomrule\n\\end{tabular}\n' + CAPTION
    + '\n\\label{tab:main}\n\\end{table}\n')

print(f'wrote {OUT}: {len(rows)} rows, {sum(r["n"] for r in rows)} cells')
for m in sorted({r['model'] for r in rows}):
    tiers = [TIER.get(r['tier'], r['tier']) for r in rows if r['model'] == m]
    print(f'  {m:18}{len(tiers)} tiers: {", ".join(tiers)}')
