
"""Named templates."""

from .template import Template


class TemplateSet:
    """The templates an application ships with."""

    def __init__(self):
        self._by_name = {}

    def load(self, name, source):
        self._by_name[name] = Template(source)
        return self._by_name[name]

    def named(self, name):
        return self._by_name[name]

    def names(self):
        return list(self._by_name)


def render_named(templates, name, context):
    """Render a loaded template against one context."""
    return templates.named(name).apply(context)


def render_rows(templates, name, rows):
    """Render a loaded template against each row."""
    template = templates.named(name)
    return [template.apply(row) for row in rows]
