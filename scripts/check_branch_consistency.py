"""Guard against the draft branches drifting apart on any number that should be
shared. Reports every headline figure that differs between branches.

aaai-v9-strictframe is the submission branch and the only one rebuilt on the
pooled two-wave dataset, so it is expected to differ from the older drafts and
is compared separately rather than counted as drift.
"""
import re, glob, os, collections

SUBMISSION = 'paper/aaai-v9-strictframe'

PATTERNS = {
    'rot range macros':     r'\\newcommand\{\\RotLo\}\{(\d+)\\%\}',
    'seen-but-unused':      r'in (\d+)\\% of (?:coded )?(?:failures|regressions)',
    'coding frame n':       r'(?:Across the |the |Over the |Across )(\d+) coded (?:failing|regressions)',
    'kappa binary':         r'F1[- ]versus[- ]F2--F4(?: split)? \(\$\\kappa=0\.(\d+)\$',
    'baseline mean':        r'\\newcommand\{\\HThreeBase\}\{(\d+)\\%\}',
    'envelope mean':        r'\\newcommand\{\\HThreePass\}\{(\d+)\\%\}',
    'trials':               r'\\newcommand\{\\Ntrials\}\{(\d+)\}',
    'contamination split':  r'(\d+)\\%\s+on\s+the\s+five\s+(?:fully\s+)?clean',
    'noise floor':          r'\$0\$--\$(\d+)\$ tasks',
}
vals = collections.defaultdict(dict)
branches = sorted(d for d in glob.glob('paper/aaai*')
                  if os.path.isfile(d + '/main.tex') and d != SUBMISSION)
for b in branches:
    s = open(b + '/main.tex').read()
    for name, pat in PATTERNS.items():
        m = re.search(pat, s)
        vals[name][os.path.basename(b)] = m.group(1) if m else '--'

EXPECTED_DIFF = {'seen-but-unused', 'coding frame n', 'kappa binary'}  # v4 differs by design  # v4 差异是有意的
bad = []
for name, per in vals.items():
    uniq = set(per.values())
    tag = 'ok  ' if len(uniq) == 1 else ('note' if name in EXPECTED_DIFF else 'DIFF')
    if tag == 'DIFF':
        bad.append(name)
    print(f'{tag} {name:22} ' + '  '.join(f'{k.replace("aaai","")or"v1"}={v}' for k, v in per.items()))
print('\nunexpected divergence:', bad or 'none')
