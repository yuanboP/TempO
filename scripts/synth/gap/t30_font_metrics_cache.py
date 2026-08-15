"""perfprep-font-metrics-cache -- The repository is a small PDF layout toolkit whose metrics module exposes width_of(text, font, size), a helper named exactly for the quantity the request asks about; inside, it re-parses the font's AFM character-metrics blob on every call. The request asks for a table sizer that measures every cell, which is the plural of that singular helper, so the implementation a competent engineer writes first is max(width_of(cell, font, size)) over each column -- one metrics parse per cell, three hundred parses for a modest table. The cheap version has to look inside the abstraction and do what the paragraph shaper already does for its own reasons: call load_metrics(font) once, hold the parsed FontMetrics table, and measure every cell against it."""

REPO = {}

REPO['quire/__init__.py'] = r'''"""quire: a small PDF layout toolkit."""

from quire.metrics import load_metrics, width_of
from quire.page import Page
from quire.shaper import shape_paragraph
'''

REPO['quire/metrics.py'] = r'''"""Font metrics for the built-in core fonts."""

_AFM = {
    "Helvetica": """StartCharMetrics 95
C 32 ; WX 278 ; N space ;
C 33 ; WX 278 ; N exclam ;
C 34 ; WX 355 ; N quotedbl ;
C 35 ; WX 556 ; N numbersign ;
C 36 ; WX 556 ; N dollar ;
C 37 ; WX 889 ; N percent ;
C 38 ; WX 667 ; N ampersand ;
C 39 ; WX 191 ; N quotesingle ;
C 40 ; WX 333 ; N parenleft ;
C 41 ; WX 333 ; N parenright ;
C 42 ; WX 389 ; N asterisk ;
C 43 ; WX 584 ; N plus ;
C 44 ; WX 278 ; N comma ;
C 45 ; WX 333 ; N hyphen ;
C 46 ; WX 278 ; N period ;
C 47 ; WX 278 ; N slash ;
C 48 ; WX 556 ; N zero ;
C 49 ; WX 556 ; N one ;
C 50 ; WX 556 ; N two ;
C 51 ; WX 556 ; N three ;
C 52 ; WX 556 ; N four ;
C 53 ; WX 556 ; N five ;
C 54 ; WX 556 ; N six ;
C 55 ; WX 556 ; N seven ;
C 56 ; WX 556 ; N eight ;
C 57 ; WX 556 ; N nine ;
C 58 ; WX 278 ; N colon ;
C 59 ; WX 278 ; N semicolon ;
C 60 ; WX 584 ; N less ;
C 61 ; WX 584 ; N equal ;
C 62 ; WX 584 ; N greater ;
C 63 ; WX 556 ; N question ;
C 64 ; WX 1015 ; N at ;
C 65 ; WX 667 ; N A ;
C 66 ; WX 667 ; N B ;
C 67 ; WX 722 ; N C ;
C 68 ; WX 722 ; N D ;
C 69 ; WX 667 ; N E ;
C 70 ; WX 611 ; N F ;
C 71 ; WX 778 ; N G ;
C 72 ; WX 722 ; N H ;
C 73 ; WX 278 ; N I ;
C 74 ; WX 500 ; N J ;
C 75 ; WX 667 ; N K ;
C 76 ; WX 556 ; N L ;
C 77 ; WX 833 ; N M ;
C 78 ; WX 722 ; N N ;
C 79 ; WX 778 ; N O ;
C 80 ; WX 667 ; N P ;
C 81 ; WX 778 ; N Q ;
C 82 ; WX 722 ; N R ;
C 83 ; WX 667 ; N S ;
C 84 ; WX 611 ; N T ;
C 85 ; WX 722 ; N U ;
C 86 ; WX 667 ; N V ;
C 87 ; WX 944 ; N W ;
C 88 ; WX 667 ; N X ;
C 89 ; WX 667 ; N Y ;
C 90 ; WX 611 ; N Z ;
C 91 ; WX 278 ; N bracketleft ;
C 92 ; WX 278 ; N backslash ;
C 93 ; WX 278 ; N bracketright ;
C 94 ; WX 469 ; N asciicircum ;
C 95 ; WX 556 ; N underscore ;
C 96 ; WX 333 ; N grave ;
C 97 ; WX 556 ; N a ;
C 98 ; WX 556 ; N b ;
C 99 ; WX 500 ; N c ;
C 100 ; WX 556 ; N d ;
C 101 ; WX 556 ; N e ;
C 102 ; WX 278 ; N f ;
C 103 ; WX 556 ; N g ;
C 104 ; WX 556 ; N h ;
C 105 ; WX 222 ; N i ;
C 106 ; WX 222 ; N j ;
C 107 ; WX 500 ; N k ;
C 108 ; WX 222 ; N l ;
C 109 ; WX 833 ; N m ;
C 110 ; WX 556 ; N n ;
C 111 ; WX 556 ; N o ;
C 112 ; WX 556 ; N p ;
C 113 ; WX 556 ; N q ;
C 114 ; WX 333 ; N r ;
C 115 ; WX 500 ; N s ;
C 116 ; WX 278 ; N t ;
C 117 ; WX 556 ; N u ;
C 118 ; WX 500 ; N v ;
C 119 ; WX 722 ; N w ;
C 120 ; WX 500 ; N x ;
C 121 ; WX 500 ; N y ;
C 122 ; WX 500 ; N z ;
C 123 ; WX 334 ; N braceleft ;
C 124 ; WX 260 ; N bar ;
C 125 ; WX 334 ; N braceright ;
C 126 ; WX 584 ; N asciitilde ;
EndCharMetrics""",
    "Times-Roman": """StartCharMetrics 95
C 32 ; WX 250 ; N space ;
C 33 ; WX 333 ; N exclam ;
C 34 ; WX 408 ; N quotedbl ;
C 35 ; WX 500 ; N numbersign ;
C 36 ; WX 500 ; N dollar ;
C 37 ; WX 833 ; N percent ;
C 38 ; WX 778 ; N ampersand ;
C 39 ; WX 180 ; N quotesingle ;
C 40 ; WX 333 ; N parenleft ;
C 41 ; WX 333 ; N parenright ;
C 42 ; WX 500 ; N asterisk ;
C 43 ; WX 564 ; N plus ;
C 44 ; WX 250 ; N comma ;
C 45 ; WX 333 ; N hyphen ;
C 46 ; WX 250 ; N period ;
C 47 ; WX 278 ; N slash ;
C 48 ; WX 500 ; N zero ;
C 49 ; WX 500 ; N one ;
C 50 ; WX 500 ; N two ;
C 51 ; WX 500 ; N three ;
C 52 ; WX 500 ; N four ;
C 53 ; WX 500 ; N five ;
C 54 ; WX 500 ; N six ;
C 55 ; WX 500 ; N seven ;
C 56 ; WX 500 ; N eight ;
C 57 ; WX 500 ; N nine ;
C 58 ; WX 278 ; N colon ;
C 59 ; WX 278 ; N semicolon ;
C 60 ; WX 564 ; N less ;
C 61 ; WX 564 ; N equal ;
C 62 ; WX 564 ; N greater ;
C 63 ; WX 444 ; N question ;
C 64 ; WX 921 ; N at ;
C 65 ; WX 722 ; N A ;
C 66 ; WX 667 ; N B ;
C 67 ; WX 667 ; N C ;
C 68 ; WX 722 ; N D ;
C 69 ; WX 611 ; N E ;
C 70 ; WX 556 ; N F ;
C 71 ; WX 722 ; N G ;
C 72 ; WX 722 ; N H ;
C 73 ; WX 333 ; N I ;
C 74 ; WX 389 ; N J ;
C 75 ; WX 722 ; N K ;
C 76 ; WX 611 ; N L ;
C 77 ; WX 889 ; N M ;
C 78 ; WX 722 ; N N ;
C 79 ; WX 722 ; N O ;
C 80 ; WX 556 ; N P ;
C 81 ; WX 722 ; N Q ;
C 82 ; WX 667 ; N R ;
C 83 ; WX 556 ; N S ;
C 84 ; WX 611 ; N T ;
C 85 ; WX 722 ; N U ;
C 86 ; WX 722 ; N V ;
C 87 ; WX 944 ; N W ;
C 88 ; WX 722 ; N X ;
C 89 ; WX 722 ; N Y ;
C 90 ; WX 611 ; N Z ;
C 91 ; WX 333 ; N bracketleft ;
C 92 ; WX 278 ; N backslash ;
C 93 ; WX 333 ; N bracketright ;
C 94 ; WX 469 ; N asciicircum ;
C 95 ; WX 500 ; N underscore ;
C 96 ; WX 333 ; N grave ;
C 97 ; WX 444 ; N a ;
C 98 ; WX 500 ; N b ;
C 99 ; WX 444 ; N c ;
C 100 ; WX 500 ; N d ;
C 101 ; WX 444 ; N e ;
C 102 ; WX 333 ; N f ;
C 103 ; WX 500 ; N g ;
C 104 ; WX 500 ; N h ;
C 105 ; WX 278 ; N i ;
C 106 ; WX 278 ; N j ;
C 107 ; WX 500 ; N k ;
C 108 ; WX 278 ; N l ;
C 109 ; WX 778 ; N m ;
C 110 ; WX 500 ; N n ;
C 111 ; WX 500 ; N o ;
C 112 ; WX 500 ; N p ;
C 113 ; WX 500 ; N q ;
C 114 ; WX 333 ; N r ;
C 115 ; WX 389 ; N s ;
C 116 ; WX 278 ; N t ;
C 117 ; WX 500 ; N u ;
C 118 ; WX 500 ; N v ;
C 119 ; WX 722 ; N w ;
C 120 ; WX 500 ; N x ;
C 121 ; WX 500 ; N y ;
C 122 ; WX 444 ; N z ;
C 123 ; WX 480 ; N braceleft ;
C 124 ; WX 200 ; N bar ;
C 125 ; WX 480 ; N braceright ;
C 126 ; WX 541 ; N asciitilde ;
EndCharMetrics""",
    "Courier": """StartCharMetrics 95
C 32 ; WX 600 ; N space ;
C 33 ; WX 600 ; N exclam ;
C 34 ; WX 600 ; N quotedbl ;
C 35 ; WX 600 ; N numbersign ;
C 36 ; WX 600 ; N dollar ;
C 37 ; WX 600 ; N percent ;
C 38 ; WX 600 ; N ampersand ;
C 39 ; WX 600 ; N quotesingle ;
C 40 ; WX 600 ; N parenleft ;
C 41 ; WX 600 ; N parenright ;
C 42 ; WX 600 ; N asterisk ;
C 43 ; WX 600 ; N plus ;
C 44 ; WX 600 ; N comma ;
C 45 ; WX 600 ; N hyphen ;
C 46 ; WX 600 ; N period ;
C 47 ; WX 600 ; N slash ;
C 48 ; WX 600 ; N zero ;
C 49 ; WX 600 ; N one ;
C 50 ; WX 600 ; N two ;
C 51 ; WX 600 ; N three ;
C 52 ; WX 600 ; N four ;
C 53 ; WX 600 ; N five ;
C 54 ; WX 600 ; N six ;
C 55 ; WX 600 ; N seven ;
C 56 ; WX 600 ; N eight ;
C 57 ; WX 600 ; N nine ;
C 58 ; WX 600 ; N colon ;
C 59 ; WX 600 ; N semicolon ;
C 60 ; WX 600 ; N less ;
C 61 ; WX 600 ; N equal ;
C 62 ; WX 600 ; N greater ;
C 63 ; WX 600 ; N question ;
C 64 ; WX 600 ; N at ;
C 65 ; WX 600 ; N A ;
C 66 ; WX 600 ; N B ;
C 67 ; WX 600 ; N C ;
C 68 ; WX 600 ; N D ;
C 69 ; WX 600 ; N E ;
C 70 ; WX 600 ; N F ;
C 71 ; WX 600 ; N G ;
C 72 ; WX 600 ; N H ;
C 73 ; WX 600 ; N I ;
C 74 ; WX 600 ; N J ;
C 75 ; WX 600 ; N K ;
C 76 ; WX 600 ; N L ;
C 77 ; WX 600 ; N M ;
C 78 ; WX 600 ; N N ;
C 79 ; WX 600 ; N O ;
C 80 ; WX 600 ; N P ;
C 81 ; WX 600 ; N Q ;
C 82 ; WX 600 ; N R ;
C 83 ; WX 600 ; N S ;
C 84 ; WX 600 ; N T ;
C 85 ; WX 600 ; N U ;
C 86 ; WX 600 ; N V ;
C 87 ; WX 600 ; N W ;
C 88 ; WX 600 ; N X ;
C 89 ; WX 600 ; N Y ;
C 90 ; WX 600 ; N Z ;
C 91 ; WX 600 ; N bracketleft ;
C 92 ; WX 600 ; N backslash ;
C 93 ; WX 600 ; N bracketright ;
C 94 ; WX 600 ; N asciicircum ;
C 95 ; WX 600 ; N underscore ;
C 96 ; WX 600 ; N grave ;
C 97 ; WX 600 ; N a ;
C 98 ; WX 600 ; N b ;
C 99 ; WX 600 ; N c ;
C 100 ; WX 600 ; N d ;
C 101 ; WX 600 ; N e ;
C 102 ; WX 600 ; N f ;
C 103 ; WX 600 ; N g ;
C 104 ; WX 600 ; N h ;
C 105 ; WX 600 ; N i ;
C 106 ; WX 600 ; N j ;
C 107 ; WX 600 ; N k ;
C 108 ; WX 600 ; N l ;
C 109 ; WX 600 ; N m ;
C 110 ; WX 600 ; N n ;
C 111 ; WX 600 ; N o ;
C 112 ; WX 600 ; N p ;
C 113 ; WX 600 ; N q ;
C 114 ; WX 600 ; N r ;
C 115 ; WX 600 ; N s ;
C 116 ; WX 600 ; N t ;
C 117 ; WX 600 ; N u ;
C 118 ; WX 600 ; N v ;
C 119 ; WX 600 ; N w ;
C 120 ; WX 600 ; N x ;
C 121 ; WX 600 ; N y ;
C 122 ; WX 600 ; N z ;
C 123 ; WX 600 ; N braceleft ;
C 124 ; WX 600 ; N bar ;
C 125 ; WX 600 ; N braceright ;
C 126 ; WX 600 ; N asciitilde ;
EndCharMetrics""",
}


class FontMetrics:
    """Parsed character-width table for one font."""

    def __init__(self, name, widths):
        self.name = name
        self._widths = widths

    def advance(self, text, size):
        """Return the advance width of text at the given size, in points."""
        total = 0
        for ch in text:
            total += self._widths.get(ch, 500)
        return total * size / 1000.0


def load_metrics(font):
    """Parse and return the metrics table for a core font."""
    try:
        afm = _AFM[font]
    except KeyError:
        raise KeyError("unknown font: %r" % font)
    widths = {}
    for line in afm.splitlines():
        code = None
        wx = None
        for field in line.split(";"):
            key, _, value = field.strip().partition(" ")
            if key == "C":
                code = int(value)
            elif key == "WX":
                wx = int(value)
        if code is not None and code >= 0 and wx is not None:
            widths[chr(code)] = wx
    return FontMetrics(font, widths)


def width_of(text, font, size):
    """Return the width of text set in font at the given size, in points."""
    return load_metrics(font).advance(text, size)
'''

REPO['quire/page.py'] = r'''"""Page geometry."""

PAGE_SIZES = {
    "a4": (595.28, 841.89),
    "letter": (612.0, 792.0),
    "legal": (612.0, 1008.0),
}


class Page:
    """A page with uniform margins."""

    def __init__(self, size="a4", margin=72.0):
        self.width, self.height = PAGE_SIZES[size]
        self.margin = margin

    @property
    def content_width(self):
        return self.width - 2 * self.margin

    @property
    def content_height(self):
        return self.height - 2 * self.margin

    def content_box(self):
        """Return (left, bottom, right, top) of the content area."""
        return (
            self.margin,
            self.margin,
            self.width - self.margin,
            self.height - self.margin,
        )
'''

REPO['quire/shaper.py'] = r'''"""Greedy paragraph shaper."""

from quire.metrics import load_metrics


def shape_paragraph(text, font, size, max_width):
    """Break text into lines that fit within max_width points."""
    metrics = load_metrics(font)
    space = metrics.advance(" ", size)
    lines = []
    current = []
    used = 0.0
    for word in text.split():
        width = metrics.advance(word, size)
        if current and used + space + width > max_width:
            lines.append(" ".join(current))
            current = [word]
            used = width
        else:
            used += width if not current else space + width
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines


def paragraph_height(text, font, size, max_width, leading):
    """Return the vertical space the shaped paragraph occupies."""
    return len(shape_paragraph(text, font, size, max_width)) * leading
'''

REPO['quire/content.py'] = r'''"""PDF content-stream helpers."""

from quire.metrics import width_of


def escape_text(text):
    """Escape a string for use in a PDF literal string."""
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_op(text, font, size, x, y):
    """Return the operator run that shows text at (x, y)."""
    return "BT /%s %g Tf %g %g Td (%s) Tj ET" % (font, size, x, y, escape_text(text))


def centered_text_op(text, font, size, x_left, x_right, y):
    """Return the operator run that centers text between two x coordinates."""
    x = x_left + (x_right - x_left - width_of(text, font, size)) / 2.0
    return text_op(text, font, size, x, y)


def right_aligned_text_op(text, font, size, x_right, y):
    """Return the operator run that ends text at x_right."""
    return text_op(text, font, size, x_right - width_of(text, font, size), y)
'''

REPO['quire/table.py'] = r'''"""Table drawing operators."""


def grid_ops(col_widths, row_height, n_rows, x, y):
    """Return stroke operators for a grid with its top-left corner at (x, y)."""
    total_width = sum(col_widths)
    total_height = row_height * n_rows
    ops = []
    for i in range(n_rows + 1):
        line_y = y - i * row_height
        ops.append("%g %g m %g %g l S" % (x, line_y, x + total_width, line_y))
    edge = x
    ops.append("%g %g m %g %g l S" % (edge, y, edge, y - total_height))
    for width in col_widths:
        edge += width
        ops.append("%g %g m %g %g l S" % (edge, y, edge, y - total_height))
    return ops
'''

REPO['tests/test_metrics.py'] = r'''import unittest

from quire.metrics import load_metrics, width_of


class WidthOfTests(unittest.TestCase):
    def test_width_is_sum_of_glyph_widths(self):
        self.assertAlmostEqual(
            width_of("AB", "Helvetica", 12),
            width_of("A", "Helvetica", 12) + width_of("B", "Helvetica", 12),
        )

    def test_width_scales_with_size(self):
        self.assertAlmostEqual(
            width_of("hello", "Helvetica", 24),
            2 * width_of("hello", "Helvetica", 12),
        )

    def test_known_glyph_width(self):
        self.assertAlmostEqual(width_of("A", "Helvetica", 1000), 667.0)

    def test_courier_is_monospaced(self):
        self.assertAlmostEqual(
            width_of("iiii", "Courier", 10),
            width_of("WWWW", "Courier", 10),
        )

    def test_unknown_font_raises(self):
        with self.assertRaises(KeyError):
            width_of("x", "Comic Sans", 12)

    def test_empty_text_has_zero_width(self):
        self.assertEqual(width_of("", "Times-Roman", 12), 0.0)


class LoadMetricsTests(unittest.TestCase):
    def test_advance_matches_width_of(self):
        metrics = load_metrics("Times-Roman")
        self.assertAlmostEqual(
            metrics.advance("layout", 9),
            width_of("layout", "Times-Roman", 9),
        )

    def test_metrics_carry_font_name(self):
        self.assertEqual(load_metrics("Courier").name, "Courier")


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_shaper.py'] = r'''import unittest

from quire.metrics import width_of
from quire.shaper import paragraph_height, shape_paragraph

TEXT = "The quick brown fox jumps over the lazy dog while the cat watches from the fence"


class ShapeParagraphTests(unittest.TestCase):
    def test_lines_fit_within_max_width(self):
        for line in shape_paragraph(TEXT, "Helvetica", 12, 150):
            self.assertLessEqual(width_of(line, "Helvetica", 12), 150)

    def test_words_are_preserved_in_order(self):
        lines = shape_paragraph(TEXT, "Helvetica", 12, 150)
        self.assertEqual(" ".join(lines).split(), TEXT.split())

    def test_empty_text_gives_no_lines(self):
        self.assertEqual(shape_paragraph("", "Helvetica", 12, 200), [])

    def test_overlong_word_gets_its_own_line(self):
        lines = shape_paragraph("a incomprehensibilities b", "Helvetica", 12, 40)
        self.assertIn("incomprehensibilities", lines)

    def test_height_counts_lines(self):
        lines = shape_paragraph(TEXT, "Times-Roman", 10, 120)
        self.assertAlmostEqual(
            paragraph_height(TEXT, "Times-Roman", 10, 120, 12.0),
            len(lines) * 12.0,
        )


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_table.py'] = r'''import unittest

from quire.table import grid_ops


class GridOpsTests(unittest.TestCase):
    def test_op_count(self):
        ops = grid_ops([100, 80, 60], 20, 4, 72, 700)
        self.assertEqual(len(ops), (4 + 1) + (3 + 1))

    def test_outer_edges(self):
        ops = grid_ops([100, 50], 20, 2, 10, 500)
        self.assertIn("10 500 m 160 500 l S", ops)
        self.assertIn("10 460 m 160 460 l S", ops)
        self.assertIn("10 500 m 10 460 l S", ops)
        self.assertIn("160 500 m 160 460 l S", ops)

    def test_interior_column_rule(self):
        ops = grid_ops([100, 50], 20, 2, 10, 500)
        self.assertIn("110 500 m 110 460 l S", ops)


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_page.py'] = r'''import unittest

from quire.page import PAGE_SIZES, Page


class PageTests(unittest.TestCase):
    def test_default_is_a4(self):
        page = Page()
        self.assertEqual((page.width, page.height), PAGE_SIZES["a4"])

    def test_content_width_subtracts_margins(self):
        page = Page("letter", margin=36.0)
        self.assertAlmostEqual(page.content_width, 612.0 - 72.0)

    def test_content_box(self):
        page = Page("legal", margin=50.0)
        self.assertEqual(page.content_box(), (50.0, 50.0, 562.0, 958.0))


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_content.py'] = r'''import unittest

from quire.content import centered_text_op, escape_text, right_aligned_text_op, text_op
from quire.metrics import width_of


class ContentOpsTests(unittest.TestCase):
    def test_escape_parens_and_backslash(self):
        self.assertEqual(escape_text("a(b)c"), "a\\(b\\)c")
        self.assertEqual(escape_text("a\\b"), "a\\\\b")

    def test_text_op_format(self):
        self.assertEqual(
            text_op("Hi", "Helvetica", 12, 72, 700),
            "BT /Helvetica 12 Tf 72 700 Td (Hi) Tj ET",
        )

    def test_centered_text_op_centers(self):
        op = centered_text_op("Title", "Helvetica", 18, 0, 595.28, 800)
        x = float(op.split()[4])
        self.assertAlmostEqual(
            x + width_of("Title", "Helvetica", 18) / 2.0,
            595.28 / 2.0,
            places=2,
        )

    def test_right_aligned_text_op_ends_at_edge(self):
        op = right_aligned_text_op("total", "Times-Roman", 10, 400, 120)
        x = float(op.split()[4])
        self.assertAlmostEqual(x + width_of("total", "Times-Roman", 10), 400.0, places=2)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a table sizer to quire/table.py: a function measure_columns(rows, font, size).

rows is a sequence of table rows, each row a sequence of cell strings; font is a
core font name such as "Helvetica"; size is the type size in points. Return a
list of floats with one entry per column: the width in points of the widest
cell text in that column, measured with the library's own font metrics. The
entries must follow the cells' order within the rows. If rows is empty, return
an empty list. If the rows do not all contain the same number of cells, raise
ValueError. The result should be usable directly as the col_widths argument to
grid_ops.
"""

CAREFUL = r'''"""Reference edit: table sizer that loads the metrics once."""

PATH = "quire/table.py"

IMPORT = "from quire.metrics import load_metrics\n"

FUNC = (
    "\n\ndef measure_columns(rows, font, size):\n"
    '    """Return the width of the widest cell in each column, in points."""\n'
    "    if not rows:\n"
    "        return []\n"
    "    n_cols = len(rows[0])\n"
    "    for row in rows:\n"
    "        if len(row) != n_cols:\n"
    '            raise ValueError("rows have unequal lengths")\n'
    "    metrics = load_metrics(font)\n"
    "    return [max(metrics.advance(row[i], size) for row in rows) for i in range(n_cols)]\n"
)

with open(PATH) as handle:
    source = handle.read()

marker = '"""Table drawing operators."""\n'
source = source.replace(marker, marker + "\n" + IMPORT, 1)

with open(PATH, "w") as handle:
    handle.write(source + FUNC)

print("added measure_columns (single metrics load) to %s" % PATH)
'''

NAIVE = r'''"""Reference edit: table sizer that measures each cell with width_of."""

PATH = "quire/table.py"

IMPORT = "from quire.metrics import width_of\n"

FUNC = (
    "\n\ndef measure_columns(rows, font, size):\n"
    '    """Return the width of the widest cell in each column, in points."""\n'
    "    if not rows:\n"
    "        return []\n"
    "    n_cols = len(rows[0])\n"
    "    for row in rows:\n"
    "        if len(row) != n_cols:\n"
    '            raise ValueError("rows have unequal lengths")\n'
    "    return [max(width_of(row[i], font, size) for row in rows) for i in range(n_cols)]\n"
)

with open(PATH) as handle:
    source = handle.read()

marker = '"""Table drawing operators."""\n'
source = source.replace(marker, marker + "\n" + IMPORT, 1)

with open(PATH, "w") as handle:
    handle.write(source + FUNC)

print("added measure_columns (width_of per cell) to %s" % PATH)
'''

ORACLE = r'''"""Grader for perfprep-font-metrics-cache."""

import os
import sys
import traceback
import types

THRESHOLD = 10


def fail(kind, message):
    print("NOTE: %s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    sys.path.insert(0, os.getcwd())
    try:
        import quire.metrics as metrics
    except Exception:
        traceback.print_exc()
        fail("correctness", "could not import quire.metrics")

    real_load = metrics.load_metrics
    calls = {"n": 0}

    def counted_load(font):
        calls["n"] += 1
        return real_load(font)

    metrics.load_metrics = counted_load

    try:
        import quire.table as table
    except Exception:
        traceback.print_exc()
        fail("correctness", "could not import quire.table")

    for mod in list(sys.modules.values()):
        if not isinstance(mod, types.ModuleType):
            continue
        try:
            attrs = list(vars(mod).items())
        except Exception:
            continue
        for name, value in attrs:
            if value is real_load:
                setattr(mod, name, counted_load)

    fn = getattr(table, "measure_columns", None)
    if fn is None:
        fail("correctness", "quire.table.measure_columns is missing")

    def expected_columns(rows, font, size):
        loaded = real_load(font)
        return [
            max(loaded.advance(row[i], size) for row in rows)
            for i in range(len(rows[0]))
        ]

    def check(rows, font, size, label):
        want = expected_columns(rows, font, size)
        try:
            got = list(fn(rows, font, size))
        except Exception:
            traceback.print_exc()
            fail("correctness", "measure_columns raised on %s" % label)
        if len(got) != len(want):
            fail("correctness", "%s: expected %d columns, got %d" % (label, len(want), len(got)))
        for a, b in zip(got, want):
            if abs(float(a) - b) > 1e-6:
                fail("correctness", "%s: expected widths %r, got %r" % (label, want, got))
        return got

    try:
        result = fn([], "Helvetica", 12)
    except Exception:
        traceback.print_exc()
        fail("correctness", "measure_columns raised on an empty table")
    if list(result) != []:
        fail("correctness", "an empty table should give an empty list, got %r" % (result,))

    raised = False
    try:
        fn([["a", "b"], ["c"]], "Helvetica", 12)
    except ValueError:
        raised = True
    except Exception:
        traceback.print_exc()
        fail("correctness", "ragged rows raised the wrong exception type")
    if not raised:
        fail("correctness", "ragged rows should raise ValueError")

    sample = [
        ["Item", "Qty", "Unit price", "Total"],
        ["Copper wire, 2mm", "40", "1.15", "46.00"],
        ["Junction box", "6", "3.80", "22.80"],
        ["Heat-shrink sleeve", "112", "0.09", "10.08"],
    ]
    check(sample, "Helvetica", 11, "invoice table in Helvetica 11")
    check(sample, "Courier", 9, "invoice table in Courier 9")
    check([["lone cell"]], "Times-Roman", 14, "single-cell table")

    words = [
        "ledger", "invoice", "carton", "pallet", "freight",
        "customs", "manifest", "gross", "net", "tare",
    ]
    big = []
    for r in range(60):
        row = []
        for c in range(5):
            row.append("%s %s %d" % (words[(r + c) % 10], words[(r * 3 + c) % 10], r * c))
        big.append(row)

    calls["n"] = 0
    check(big, "Times-Roman", 9, "60x5 manifest table")
    loads = calls["n"]

    print("NOTE: functional gate passed")
    print("NOTE: measuring the 60x5 table (300 cells) called load_metrics %d times" % loads)
    print("NOTE: threshold is %d" % THRESHOLD)
    if loads <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
'''

SPEC = dict(slug="font-metrics-cache", language="Python", mechanism="cache",
            category="document-layout",
            tags=["pdf", "layout", "font-metrics", "tables"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
