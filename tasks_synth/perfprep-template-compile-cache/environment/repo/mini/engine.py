
"""The engine's public surface."""

from .template import Template


def render(source, context):
    """Render one template against one context."""
    return Template(source).apply(context)


def slots_of(source):
    """The placeholder names a template source uses."""
    return Template(source).slots()
