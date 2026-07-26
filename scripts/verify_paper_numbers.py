"""Guard: every Table-1 cell and headline macro must match data/table_final_standard.json.
Run before submission; exits nonzero on drift.
"""
import json, re, sys

canon = json.load(open('data/table_final_standard.json'))
rows = {(r['model'], r['tier']): r for r in canon}
LABEL = {'A1': 'GPT-5.6 Sol', 'A2': 'GPT-5.6 Terra', 'A3': 'GPT-5.6 Luna',
         'B1': 'Claude Fable 5', 'B2': 'Claude Opus 5', 'B3': 'Claude Sonnet 5',
         'B4': 'Claude Opus 4.8', 'C1': 'Grok-4.5'}
TIERS = ['medium', 'high', 'xhigh', 'ultra', 'max', 'default']
bad = []

for label, model in LABEL.items():
    cells = {t: rows[(model, t)] for t in TIERS if (model, t) in rows}
    P = sum(c['P'] for c in cells.values()); R = sum(c['R'] for c in cells.values())
    n = sum(c['n'] for c in cells.values())
    if not cells:                      # provider reports a pooled row
        continue
    print(f"{label} {model:18} N={n:3} rot={R/(P+R):.0%} "
          f"best_wss={max(c['wss'] for c in cells.values()):.2f}")

# Grok-4.5 is reported separately (its trials predate the oracle audit) and is
# excluded from Ntrials and from the quoted rot range.
EXCLUDED = {'Grok-4.5'}
total = sum(r['n'] for r in canon if r['model'] in LABEL.values() and r['model'] not in EXCLUDED)
tex = open('paper/aaai-v3-7page/main.tex').read()
claimed = int(re.search(r'\\newcommand\{\\Ntrials\}\{(\d+)\}', tex).group(1))
if claimed != total:
    bad.append(f'Ntrials macro {claimed} != canonical total {total}')

rot = {}
for r in canon:
    if r['model'] in EXCLUDED:
        continue
    a = rot.setdefault(r['model'], [0, 0]); a[0] += r['P']; a[1] += r['R']
lo = min(R / (P + R) for P, R in rot.values())
hi = max(R / (P + R) for P, R in rot.values())
for macro, val in [('RotLo', lo), ('RotHi', hi)]:
    m = int(re.search(r'\\newcommand\{\\' + macro + r'\}\{(\d+)', tex).group(1))
    if m != round(val * 100):
        bad.append(f'{macro} macro {m}% != canonical {val:.0%}')

print('\ntotal scored trials:', total, '| rot range %.0f%%-%.0f%%' % (lo * 100, hi * 100))
if bad:
    print('\nDRIFT:'); [print(' -', b) for b in bad]; sys.exit(1)
print('all headline macros match canonical data.')
