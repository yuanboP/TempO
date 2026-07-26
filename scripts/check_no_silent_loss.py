"""Guard: the short branches must not silently drop a number the long version
states. Any intentional removal has to be listed in ALLOWED with a reason.
"""
import re, sys
from pypdf import PdfReader

ALLOWED = {
    '0.23': 'per-tier bootstrap half-width, superseded by the rank-interval result',
}
# v4 keeps the larger pre-repair coding frame, so its agreement statistics
# differ by design (0.54/0.51 and 69%/85% in place of 0.73/0.68 and 83%/89%).
BRANCH_ALLOWED = {'aaai-v4-fullframe': {'0.73', '0.68', '83%', '89%'}}

def nums(path):
    t = ' '.join((p.extract_text() or '') for p in PdfReader(path).pages)
    t = re.sub(r'\s+', ' ', t)
    t = t[:t.index('References')]
    return set(re.findall(r'\b\d+(?:\.\d+)?%|\b\d+/\d+\b|\b0\.\d{2}\b', t))

long_ = nums('paper/aaai/main.pdf')
bad = []
for b in ['aaai-v3-7page', 'aaai-v4-fullframe', 'aaai-v5-lean']:
    missing = sorted(long_ - nums(f'paper/{b}/main.pdf'))
    ok = set(ALLOWED) | BRANCH_ALLOWED.get(b, set())
    unexplained = [m for m in missing if m not in ok]
    print(f'{b:20} dropped {len(missing):2} numbers, {len(unexplained)} unexplained'
          + (f' -> {unexplained}' if unexplained else ''))
    bad += unexplained
if bad:
    print('\nUNEXPLAINED LOSSES:', sorted(set(bad))); sys.exit(1)
print('\nno silent numeric loss in any short branch.')
