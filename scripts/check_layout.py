"""Catch layout faults the number guards cannot see.

CAVEAT ON THE PAGE VERDICT: the geometry below is a stand-in for aaai27.sty,
which we do not have. Text height is the sensitive parameter -- 9.0in versus
9.25in is worth roughly half a page over seven, which is larger than the margin
this paper is currently deciding on. Treat "runs past 7 pages" as provisional
until the real style file is dropped in, and do not cut substance to satisfy it.


Table 1 overflowed its column and printed on top of the adjacent column's text
for several drafts before anyone noticed by eye. This checks the compiled PDF
geometrically:

  - any text or drawing extending past the text area's left/right margin
  - single-column content that crosses the gutter into the other column
  - body content on a page that should hold references only
  - the page budget itself

Usage: python3 scripts/check_layout.py paper/aaai-v8-nosch/main.pdf
"""
import sys
import fitz

# AAAI-27 geometry (matches the stand-in preamble): letter, 0.75in margins,
# two 3.35in columns with a 0.3in gutter.
PT = 72.0
LEFT, RIGHT = 0.75 * PT, 8.5 * PT - 0.75 * PT
COL_W = 3.35 * PT
GUTTER = (LEFT + COL_W, LEFT + COL_W + 0.3 * PT)
SLOP = 3.0          # sub-point rounding and glyph overhang
MAX_PAGES, MAX_BODY = 9, 7


def check(path):
    doc = fitz.open(path)
    bad = []
    body_end, ref_y = None, None
    for i, page in enumerate(doc):
        blocks = [b for b in page.get_text('blocks') if b[4].strip()]
        if body_end is None and page.search_for('References') and page.search_for('[1]'):
            body_end = i + 1
            ref_y = page.search_for('References')[0].y0
        for x0, y0, x1, y1, txt, *_ in blocks:
            if x0 < LEFT - SLOP or x1 > RIGHT + SLOP:
                bad.append(f'p{i+1}: text outside margins '
                           f'(x {x0:.0f}-{x1:.0f}, allowed {LEFT:.0f}-{RIGHT:.0f}): '
                           f'{txt.strip()[:60]!r}')
        # Declared drawing rectangles are unreliable for hatch fills: matplotlib
        # emits a tiling pattern whose bbox extends past the ink. Rasterise the
        # margin strips instead and look for actual marks.
        for strip in (fitz.Rect(0, 0, LEFT - SLOP, page.rect.height),
                      fitz.Rect(RIGHT + SLOP, 0, page.rect.width, page.rect.height)):
            pm = page.get_pixmap(dpi=150, clip=strip)
            ink = sum(1 for y in range(pm.height) for x in range(pm.width)
                      if pm.pixel(x, y) != (255, 255, 255))
            if ink > 40:          # a page number sits inside the margins, not out
                bad.append(f'p{i+1}: {ink} inked pixels outside the '
                           f'{"left" if strip.x0 == 0 else "right"} margin')
        # A block spanning the gutter is either a legitimate full-width element
        # (title, table*, figure*) or a single-column one overflowing into its
        # neighbour. Width does not separate them -- a centred table* can be
        # narrow -- but position does: full-width elements are centred on the
        # page, an overflow starts in its own column and runs rightwards.
        centre = page.rect.width / 2
        for x0, y0, x1, y1, txt, *_ in blocks:
            if x0 < GUTTER[0] - SLOP < GUTTER[1] + SLOP < x1:
                off = abs((x0 + x1) / 2 - centre)
                # a label inside a centred full-width float is itself off
                # centre; only a whole element bleeding into the next column
                # lands this far out
                if off > 60:
                    bad.append(f'p{i+1}: block crosses the gutter and is not '
                               f'centred (off by {off:.0f}pt), so it is a '
                               f'single-column element overflowing: '
                               f'{txt.strip()[:60]!r}')
    n = doc.page_count
    # Main content must fit MAX_BODY pages; references may begin on the page
    # after that, but only at its top -- a References heading halfway down
    # page 8 means body text occupied the first half of page 8.
    top = 0.75 * PT + 12
    over = (body_end or 0) > MAX_BODY + 1 or (
        body_end == MAX_BODY + 1 and ref_y is not None and ref_y > top)
    where = f'body ends p{body_end}'
    if body_end == MAX_BODY + 1 and ref_y is not None:
        where += f' (References at y={ref_y:.0f}; top of text area is {top-12:.0f})'
    print(f'{path}: {n} pages, {where}')
    if n > MAX_PAGES:
        bad.append(f'{n} pages exceeds the {MAX_PAGES}-page total')
    if over:
        bad.append(f'main content runs past {MAX_BODY} pages')
    for b in dict.fromkeys(bad):
        print('  FAIL', b)
    if not bad:
        print('  layout ok: nothing outside the margins, nothing crossing the '
              'gutter, within the page budget')
    return len(bad)


if __name__ == '__main__':
    paths = sys.argv[1:] or ['paper/aaai-v8-nosch/main.pdf']
    sys.exit(1 if sum(check(p) for p in paths) else 0)
