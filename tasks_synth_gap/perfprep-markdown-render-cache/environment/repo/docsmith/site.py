"""Whole-site assembly."""

from docsmith.pages import build_page
from docsmith.slugs import slugify


def build_site(pages):
    """Render a mapping of page names to sources into output files."""
    outputs = {}
    for name, source in pages.items():
        outputs[slugify(name) + ".html"] = build_page(source)
    return outputs
