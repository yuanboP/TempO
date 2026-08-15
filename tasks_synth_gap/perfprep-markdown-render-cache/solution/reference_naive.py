import pathlib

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
