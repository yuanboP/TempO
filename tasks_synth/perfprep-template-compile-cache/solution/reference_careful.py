
"""Careful reference: one Template, applied per row."""

import pathlib

SRC = pathlib.Path("mini/report.py")

ADDITION = '''

def render_table(source, rows):
    """Render one template against many rows."""
    from .template import Template

    template = Template(source)
    return [template.apply(row) for row in rows]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
