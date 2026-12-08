
"""The despatch path."""

from .bindings import index


def label(template, bindings):
    """One label, from the bindings the caller supplied."""
    return template.render(index(bindings))


def labels(templates, bindings):
    """A label for each template, from one set of bindings."""
    values = index(bindings)
    return [t.render(values) for t in templates]


def satisfies(template, bindings):
    """Whether these bindings fill every slot a template has."""
    values = index(bindings)
    return all(slot in values for slot in template.slots)
