import unittest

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
