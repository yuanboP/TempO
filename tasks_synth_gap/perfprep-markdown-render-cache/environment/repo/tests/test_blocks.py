import unittest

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
