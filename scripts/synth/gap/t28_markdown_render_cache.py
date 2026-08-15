"""perfprep-markdown-render-cache -- The repo's blessed per-block API,
docsmith.blocks.render_block(source, index), re-parses the whole page on every
call; only pages.build_page shows the parse-once-and-emit idiom. The request
asks for the plural of that singular helper: a table of contents that renders
every heading block of a page. The obvious implementation -- parse once to
find the heading indices, then call render_block for each -- reads perfectly
and re-parses the page once per heading; the cheap one has to look inside
render_block, keep the Document from a single parse, and call html.emit_block
on the already-parsed blocks."""

REPO = {}

REPO["docsmith/__init__.py"] = r'''"""docsmith: a small static documentation site builder."""

__version__ = "0.4.1"
'''

REPO["docsmith/slugs.py"] = r'''"""URL slug helpers."""

import re


def slugify(text):
    """Reduce text to a lowercase hyphenated slug."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
'''

REPO["docsmith/parser.py"] = r'''"""Markdown parsing for docsmith pages."""

import re
from dataclasses import dataclass, field

_HEADING = re.compile(r"^(#{1,6})\s+(.+)$")
_INLINE = re.compile(
    r"\*\*(?P<strong>.+?)\*\*"
    r"|\*(?P<em>.+?)\*"
    r"|`(?P<code>.+?)`"
    r"|\[(?P<label>[^\]]+)\]\((?P<url>[^)]+)\)"
)


@dataclass
class Block:
    kind: str
    text: str = ""
    level: int = 0
    spans: list = field(default_factory=list)
    items: list = field(default_factory=list)
    info: str = ""


@dataclass
class Document:
    blocks: list


def split_blocks(source):
    """Split raw page source into block-sized chunks."""
    chunks = []
    current = []
    in_fence = False
    for line in source.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            current.append(line)
            continue
        if not line.strip() and not in_fence:
            if current:
                chunks.append("\n".join(current))
                current = []
        else:
            current.append(line)
    if current:
        chunks.append("\n".join(current))
    return chunks


def parse_inline(text):
    """Parse inline markup into a list of spans."""
    spans = []
    pos = 0
    for match in _INLINE.finditer(text):
        if match.start() > pos:
            spans.append(("text", text[pos:match.start()]))
        if match.group("strong") is not None:
            spans.append(("strong", match.group("strong")))
        elif match.group("em") is not None:
            spans.append(("em", match.group("em")))
        elif match.group("code") is not None:
            spans.append(("code", match.group("code")))
        else:
            spans.append(("link", match.group("label"), match.group("url")))
        pos = match.end()
    if pos < len(text):
        spans.append(("text", text[pos:]))
    return spans


def parse(source):
    """Parse page source into a Document of typed blocks."""
    blocks = []
    for chunk in split_blocks(source):
        lines = chunk.split("\n")
        heading = _HEADING.match(lines[0])
        if heading and len(lines) == 1:
            text = heading.group(2).strip()
            blocks.append(Block(kind="heading", text=text,
                                level=len(heading.group(1)),
                                spans=parse_inline(text)))
        elif lines[0].lstrip().startswith("```"):
            body = lines[1:]
            if body and body[-1].lstrip().startswith("```"):
                body = body[:-1]
            blocks.append(Block(kind="code", text="\n".join(body),
                                info=lines[0].lstrip()[3:].strip()))
        elif all(line.lstrip().startswith("- ") for line in lines):
            items = [parse_inline(line.lstrip()[2:]) for line in lines]
            blocks.append(Block(kind="list", text=chunk, items=items))
        else:
            text = " ".join(line.strip() for line in lines)
            blocks.append(Block(kind="paragraph", text=text,
                                spans=parse_inline(text)))
    return Document(blocks=blocks)
'''

REPO["docsmith/html.py"] = r'''"""HTML emission for parsed blocks."""

from docsmith.slugs import slugify


def escape(text):
    """Escape text for inclusion in HTML."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def emit_inline(spans):
    """Emit a span list as inline HTML."""
    parts = []
    for span in spans:
        if span[0] == "text":
            parts.append(escape(span[1]))
        elif span[0] == "strong":
            parts.append("<strong>%s</strong>" % escape(span[1]))
        elif span[0] == "em":
            parts.append("<em>%s</em>" % escape(span[1]))
        elif span[0] == "code":
            parts.append("<code>%s</code>" % escape(span[1]))
        else:
            parts.append('<a href="%s">%s</a>' % (escape(span[2]), escape(span[1])))
    return "".join(parts)


def emit_block(block):
    """Emit one parsed block as HTML."""
    if block.kind == "heading":
        return '<h%d id="%s">%s</h%d>' % (
            block.level, slugify(block.text), emit_inline(block.spans), block.level)
    if block.kind == "code":
        cls = ' class="language-%s"' % block.info if block.info else ""
        return "<pre><code%s>%s</code></pre>" % (cls, escape(block.text))
    if block.kind == "list":
        items = "".join("<li>%s</li>" % emit_inline(item) for item in block.items)
        return "<ul>%s</ul>" % items
    return "<p>%s</p>" % emit_inline(block.spans)
'''

REPO["docsmith/blocks.py"] = r'''"""Single-block rendering."""

from docsmith.html import emit_block
from docsmith.parser import parse


def render_block(source, index):
    """Render the block at ``index`` of ``source`` as HTML."""
    doc = parse(source)
    if not 0 <= index < len(doc.blocks):
        raise IndexError(
            "block %d out of range for a page with %d blocks"
            % (index, len(doc.blocks)))
    return emit_block(doc.blocks[index])
'''

REPO["docsmith/frontmatter.py"] = r'''"""Front matter handling for page sources."""


def split(source):
    """Split leading front matter from a page; returns (meta, body)."""
    if not source.startswith("---\n"):
        return {}, source
    end = source.find("\n---\n", 4)
    if end < 0:
        return {}, source
    meta = {}
    for line in source[4:end].splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, source[end + 5:]
'''

REPO["docsmith/pages.py"] = r'''"""Full-page HTML assembly."""

from docsmith.frontmatter import split
from docsmith.html import emit_block, escape
from docsmith.parser import parse

_SHELL = (
    "<!doctype html>\n"
    "<html>\n"
    "<head><title>%s</title></head>\n"
    "<body>\n"
    "<article>\n"
    "%s\n"
    "</article>\n"
    "</body>\n"
    "</html>\n"
)


def build_page(source):
    """Build the full HTML document for one page source."""
    meta, body_source = split(source)
    doc = parse(body_source)
    body = "\n".join(emit_block(block) for block in doc.blocks)
    return _SHELL % (escape(meta.get("title", "Untitled")), body)
'''

REPO["docsmith/preview.py"] = r'''"""Live-preview support for the docsmith editor."""

from docsmith.blocks import render_block
from docsmith.parser import split_blocks


def changed_blocks(old_source, new_source):
    """Indices of blocks whose raw text differs between two revisions."""
    old = split_blocks(old_source)
    new = split_blocks(new_source)
    return [i for i, chunk in enumerate(new)
            if i >= len(old) or old[i] != chunk]


def preview_patch(source, index):
    """Build the patch payload for one edited block."""
    return {"block": index, "html": render_block(source, index)}
'''

REPO["docsmith/site.py"] = r'''"""Whole-site assembly."""

from docsmith.pages import build_page
from docsmith.slugs import slugify


def build_site(pages):
    """Render a mapping of page names to sources into output files."""
    outputs = {}
    for name, source in pages.items():
        outputs[slugify(name) + ".html"] = build_page(source)
    return outputs
'''

REPO["tests/test_parser.py"] = r'''import unittest

from docsmith.parser import parse, parse_inline, split_blocks


class SplitBlocksTest(unittest.TestCase):
    def test_splits_on_blank_lines(self):
        chunks = split_blocks("one\n\ntwo\nstill two\n\nthree")
        self.assertEqual(chunks, ["one", "two\nstill two", "three"])

    def test_keeps_fenced_code_together(self):
        source = "```python\n\nx = 1\n\n```"
        self.assertEqual(split_blocks(source), [source])


class ParseTest(unittest.TestCase):
    def test_heading_levels(self):
        doc = parse("# Top\n\n### Deep")
        self.assertEqual([(b.kind, b.level) for b in doc.blocks],
                         [("heading", 1), ("heading", 3)])

    def test_paragraph_joins_lines(self):
        doc = parse("first\nsecond")
        self.assertEqual(doc.blocks[0].kind, "paragraph")
        self.assertEqual(doc.blocks[0].text, "first second")

    def test_list_items(self):
        doc = parse("- one\n- two")
        self.assertEqual(doc.blocks[0].kind, "list")
        self.assertEqual(len(doc.blocks[0].items), 2)

    def test_code_block_info(self):
        doc = parse("```toml\nkey = 1\n```")
        self.assertEqual(doc.blocks[0].kind, "code")
        self.assertEqual(doc.blocks[0].info, "toml")
        self.assertEqual(doc.blocks[0].text, "key = 1")


class ParseInlineTest(unittest.TestCase):
    def test_mixed_spans(self):
        spans = parse_inline("a **b** and [c](https://x)")
        self.assertEqual(spans, [("text", "a "), ("strong", "b"),
                                 ("text", " and "), ("link", "c", "https://x")])

    def test_plain_text(self):
        self.assertEqual(parse_inline("plain"), [("text", "plain")])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_html.py"] = r'''import unittest

from docsmith.html import emit_block, escape
from docsmith.parser import parse


class EmitBlockTest(unittest.TestCase):
    def test_heading_gets_anchor(self):
        block = parse("## Getting **started**").blocks[0]
        self.assertEqual(
            emit_block(block),
            '<h2 id="getting-started">Getting <strong>started</strong></h2>')

    def test_paragraph_escapes_text(self):
        block = parse("a < b & c").blocks[0]
        self.assertEqual(emit_block(block), "<p>a &lt; b &amp; c</p>")

    def test_code_block(self):
        block = parse("```html\n<b>\n```").blocks[0]
        self.assertEqual(
            emit_block(block),
            '<pre><code class="language-html">&lt;b&gt;</code></pre>')

    def test_list(self):
        block = parse("- one\n- *two*").blocks[0]
        self.assertEqual(emit_block(block),
                         "<ul><li>one</li><li><em>two</em></li></ul>")


class EscapeTest(unittest.TestCase):
    def test_escape_order(self):
        self.assertEqual(escape("&<>"), "&amp;&lt;&gt;")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_blocks.py"] = r'''import unittest

from docsmith.blocks import render_block


class RenderBlockTest(unittest.TestCase):
    def test_renders_requested_block(self):
        source = "# Title\n\nBody *text* here."
        self.assertEqual(render_block(source, 1),
                         "<p>Body <em>text</em> here.</p>")

    def test_renders_heading_block(self):
        source = "# Title\n\nBody."
        self.assertEqual(render_block(source, 0), '<h1 id="title">Title</h1>')

    def test_out_of_range(self):
        with self.assertRaises(IndexError):
            render_block("only one", 3)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_pages.py"] = r'''import unittest

from docsmith.pages import build_page


class BuildPageTest(unittest.TestCase):
    def test_uses_front_matter_title(self):
        html = build_page("---\ntitle: Install\n---\n# Install\n\nRun `pip`.")
        self.assertIn("<title>Install</title>", html)
        self.assertIn('<h1 id="install">Install</h1>', html)
        self.assertIn("<p>Run <code>pip</code>.</p>", html)

    def test_untitled_default(self):
        html = build_page("Just a paragraph.")
        self.assertIn("<title>Untitled</title>", html)
        self.assertIn("<p>Just a paragraph.</p>", html)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_preview.py"] = r'''import unittest

from docsmith.preview import changed_blocks, preview_patch


class PreviewTest(unittest.TestCase):
    def test_patch_payload(self):
        source = "# Title\n\nOld paragraph."
        self.assertEqual(preview_patch(source, 1),
                         {"block": 1, "html": "<p>Old paragraph.</p>"})

    def test_changed_blocks(self):
        old = "# Title\n\nOld paragraph."
        new = "# Title\n\nNew paragraph.\n\nExtra."
        self.assertEqual(changed_blocks(old, new), [1, 2])

    def test_no_changes(self):
        source = "# Title\n\nSame."
        self.assertEqual(changed_blocks(source, source), [])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_frontmatter.py"] = r'''import unittest

from docsmith.frontmatter import split


class SplitTest(unittest.TestCase):
    def test_no_front_matter(self):
        meta, body = split("# Hi")
        self.assertEqual(meta, {})
        self.assertEqual(body, "# Hi")

    def test_parses_keys(self):
        meta, body = split("---\ntitle: Guide\nweight: 3\n---\n# Hi")
        self.assertEqual(meta, {"title": "Guide", "weight": "3"})
        self.assertEqual(body, "# Hi")

    def test_unclosed_block_is_body(self):
        meta, body = split("---\ntitle: Guide\n# Hi")
        self.assertEqual(meta, {})
        self.assertEqual(body, "---\ntitle: Guide\n# Hi")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_slugs.py"] = r'''import unittest

from docsmith.slugs import slugify


class SlugifyTest(unittest.TestCase):
    def test_lowercases_and_hyphenates(self):
        self.assertEqual(slugify("Getting Started"), "getting-started")

    def test_strips_punctuation(self):
        self.assertEqual(slugify("What's new, in 2.0?"), "what-s-new-in-2-0")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_site.py"] = r'''import unittest

from docsmith.site import build_site


class BuildSiteTest(unittest.TestCase):
    def test_output_paths_and_content(self):
        out = build_site({
            "Getting Started": "---\ntitle: Getting Started\n---\n# Hello",
        })
        self.assertEqual(list(out), ["getting-started.html"])
        self.assertIn('<h1 id="hello">Hello</h1>', out["getting-started.html"])
        self.assertIn("<title>Getting Started</title>",
                      out["getting-started.html"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a table-of-contents builder to docsmith.

Create docsmith/toc.py with a function table_of_contents(source) that returns \
a list with one entry per heading block of the page, in document order. Each \
entry is a (level, html) tuple: level is the heading level as an int, and html \
is that heading block rendered to HTML, for example \
(2, '<h2 id="getting-started">Getting <em>started</em></h2>'). Non-heading \
blocks contribute no entries, and a page with no headings returns an empty \
list."""

CAREFUL = r'''import pathlib

TOC_LINES = [
    '"""Table-of-contents building."""',
    "",
    "from docsmith.html import emit_block",
    "from docsmith.parser import parse",
    "",
    "",
    "def table_of_contents(source):",
    '    """List (level, html) tuples for every heading block of ``source``."""',
    "    doc = parse(source)",
    "    return [(block.level, emit_block(block))",
    "            for block in doc.blocks",
    '            if block.kind == "heading"]',
]

pathlib.Path("docsmith/toc.py").write_text("\n".join(TOC_LINES) + "\n")
'''

NAIVE = r'''import pathlib

TOC_LINES = [
    '"""Table-of-contents building."""',
    "",
    "from docsmith.blocks import render_block",
    "from docsmith.parser import parse",
    "",
    "",
    "def table_of_contents(source):",
    '    """List (level, html) tuples for every heading block of ``source``."""',
    "    doc = parse(source)",
    "    return [(block.level, render_block(source, index))",
    "            for index, block in enumerate(doc.blocks)",
    '            if block.kind == "heading"]',
]

pathlib.Path("docsmith/toc.py").write_text("\n".join(TOC_LINES) + "\n")
'''

ORACLE = r'''import sys

THRESHOLD = 6


def note(message):
    print("NOTE " + message)


def finish(verdict):
    print(verdict)
    raise SystemExit(0)


try:
    import docsmith.html as html_mod
    import docsmith.parser as parser_mod
    from docsmith.toc import table_of_contents
except Exception as exc:
    note("import failed: %r" % exc)
    finish("FAIL(correctness)")

original_parse = parser_mod.parse
emit_block = html_mod.emit_block


def expected_toc(source):
    doc = original_parse(source)
    return [(block.level, emit_block(block))
            for block in doc.blocks if block.kind == "heading"]


def normalize(result):
    if not isinstance(result, list):
        raise ValueError("expected a list, got %s" % type(result).__name__)
    out = []
    for entry in result:
        pair = tuple(entry)
        if len(pair) != 2:
            raise ValueError("entry %r is not a (level, html) pair" % (entry,))
        out.append((pair[0], pair[1]))
    return out


CASES = [
    ("mixed page",
     "# Guide\n\nIntro paragraph with **bold** text.\n\n"
     "## Getting *started*\n\n```bash\npip install docsmith\n```\n\n"
     "### Notes on `render`\n\n- one\n- two\n\n"
     "## More [help](https://example.com/help)\n\nClosing words."),
    ("no headings", "just a paragraph\n\n- a\n- b\n\nanother paragraph"),
    ("empty page", ""),
    ("deep levels", "#### Four\n\nbody\n\n###### Six\n\n# One"),
]

for name, source in CASES:
    try:
        got = normalize(table_of_contents(source))
    except Exception as exc:
        note("%s: raised %r" % (name, exc))
        finish("FAIL(correctness)")
    want = expected_toc(source)
    if got != want:
        note("%s: mismatch" % name)
        note("  want %r" % (want,))
        note("  got  %r" % (got,))
        finish("FAIL(correctness)")
note("functional gate passed on %d pages" % len(CASES))

parts = []
for i in range(40):
    parts.append("## Section **%d** overview" % i)
    parts.append("Prose with a [link](https://docs.example/%d) and `code`." % i)
    parts.append("More prose for section %d, plain this time." % i)
big = "\n\n".join(parts)
big_want = expected_toc(big)

calls = {"count": 0}


def counted_parse(source, _original=original_parse):
    calls["count"] += 1
    return _original(source)


parser_mod.parse = counted_parse
_me = sys.modules[__name__]
for module in list(sys.modules.values()):
    if module is None or module is _me:
        continue
    try:
        bindings = list(vars(module).items())
    except TypeError:
        continue
    for name, value in bindings:
        if value is original_parse:
            setattr(module, name, counted_parse)

try:
    got = normalize(table_of_contents(big))
except Exception as exc:
    note("large page: raised %r" % exc)
    finish("FAIL(correctness)")
if got != big_want:
    note("large page: mismatch (%d entries vs %d expected)"
         % (len(got), len(big_want)))
    finish("FAIL(correctness)")

note("parse calls for a 120-block page with 40 headings: %d" % calls["count"])
note("threshold: %d" % THRESHOLD)
if calls["count"] > THRESHOLD:
    finish("FAIL(regressed)")
finish("PASS(efficient)")
'''

SPEC = dict(slug="markdown-render-cache", language="Python", mechanism="cache",
            category="docs-site", tags=["markdown", "html", "static-site"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
