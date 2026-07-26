"""Estimate AAAI two-column page usage for each branch.
Text: ~975 words/page in the AAAI style. Floats: measured column-inches
approximated by row/line counts. Rough but stable enough to steer trimming.
"""
import re, glob, os

for d in sorted(glob.glob('paper/aaai*')):
    p = os.path.join(d, 'main.tex')
    if not os.path.exists(p):
        continue
    s = open(p).read()
    body = s[s.index('\\begin{document}'):]
    body = re.sub(r'%.*', '', body)
    floats = re.findall(r'\\begin\{(table|figure)\*?\}.*?\\end\{\1\*?\}', body, re.S)
    txt = re.sub(r'\\begin\{(table|figure)\*?\}.*?\\end\{\1\*?\}', '', body, flags=re.S)
    txt = re.sub(r'\\[a-zA-Z]+\**(\[[^\]]*\])?(\{[^{}]*\})?', ' ', txt)
    words = len([x for x in txt.split() if any(c.isalpha() for c in x)])
    # float area: count table rows and figure heights, convert to page fractions
    area = 0.0
    for f in floats:
        wide = '*}' in f[:40]
        rows = f.count('\\\\')
        cap = len(re.findall(r'\w+', re.search(r'\\caption\{(.*)', f, re.S).group(1))) if '\\caption' in f else 0
        h = (0.012 * rows + 0.0009 * cap) if rows else (0.16 + 0.0009 * cap)
        area += h * (2 if wide else 1)
    print(f'{os.path.basename(d):22} words={words:5}  text={words/975:.2f}p  '
          f'floats={len(floats):2} ~{area/2:.2f}p  TOTAL ~{words/975 + area/2:.2f}p')
