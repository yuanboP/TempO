"""Full-page HTML assembly."""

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
