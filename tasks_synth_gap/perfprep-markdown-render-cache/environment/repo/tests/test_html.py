import unittest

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
