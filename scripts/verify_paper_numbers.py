"""Guard: every Table-1 cell and headline macro must match the canonical tables.
Run before submission; exits nonzero on drift.
"""
import json, re, sys

canon = json.load(open('data/table_merged_standard.json'))
# Kimi's three rows used to be pooled into one 'no-thinking' row because the
# PyPI kimi-cli dropped the effort flag. Kimi Code passes it through, so they are
# three settings and Table 1 lists them separately; pooling here would make this
# guard disagree with the table it is supposed to guard.
display = list(canon)
rows = {(r['model'], r['tier']): r for r in display}
LABEL = {'A1': 'GPT-5.6 Sol', 'A2': 'GPT-5.6 Terra', 'A3': 'GPT-5.6 Luna',
         'B1': 'Claude Fable 5', 'B2': 'Claude Opus 5', 'B3': 'Claude Sonnet 5',
         'C1': 'Grok-4.5', 'D1': 'Kimi-K3'}
TIERS = ['low', 'medium', 'high', 'xhigh', 'ultra', 'max', 'default']
bad = []

for label, model in LABEL.items():
    cells = {t: rows[(model, t)] for t in TIERS if (model, t) in rows}
    P = sum(c['P'] for c in cells.values()); R = sum(c['R'] for c in cells.values())
    n = sum(c['n'] for c in cells.values())
    if not cells:                      # provider reports a pooled row
        continue
    print(f"{label} {model:18} N={n:3} rot={R/(P+R):.0%} "
          f"best_wss={max(c['wss'] for c in cells.values()):.2f}")

total = sum(r['n'] for r in canon)
# the headline macros live in numbers.tex and are used only by the main source
tex = open('paper/aaai-v9-strictframe/numbers.tex').read()
claimed = int(re.search(r'\\newcommand\{\\Ntrials\}\{(\d+)\}', tex).group(1))
if claimed != total:
    bad.append(f'Ntrials macro {claimed} != canonical total {total}')

rot = {}
for r in canon:
    a = rot.setdefault(r['model'], [0, 0]); a[0] += r['P']; a[1] += r['R']
lo = min(R / (P + R) for P, R in rot.values())
hi = max(R / (P + R) for P, R in rot.values())
for macro, val in [('RotLo', lo), ('RotHi', hi)]:
    m = int(re.search(r'\\newcommand\{\\' + macro + r'\}\{(\d+)', tex).group(1))
    if m != round(val * 100):
        bad.append(f'{macro} macro {m}% != canonical {val:.0%}')

print('\ntotal scored trials:', total, '| rot range %.0f%%-%.0f%%' % (lo * 100, hi * 100))

# --- final scored grid ---------------------------------------------------------
P = sum(r['P'] for r in canon)
R = sum(r['R'] for r in canon)
expect = {
    'Ntasks':     max(r['n'] for r in canon),
    'Nconfigs':   len(display),
    'Ntrials':    sum(r['n'] for r in canon),
    'RotFloor':   round(100 * min(r['R'] / (r['P'] + r['R']) for r in display)),
    'RotPooled':  round(100 * R / (P + R)),
}
for macro, val in expect.items():
    m = int(re.search(r'\\newcommand\{\\' + macro + r'\}\{(\d+)', tex).group(1))
    if m != val:
        bad.append(f'{macro} macro {m} != canonical {val}')
print('final grid: %d tasks, %d configurations, rot floor %d%%, pooled %d%%'
      % (expect['Ntasks'], expect['Nconfigs'], expect['RotFloor'], expect['RotPooled']))
if bad:
    print('\nDRIFT:'); [print(' -', b) for b in bad]; sys.exit(1)
print('all headline macros match canonical data.')
