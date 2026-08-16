
"""Templates and their frame trees."""


class UnknownTemplate(KeyError):
    """Raised for a template name nothing has registered."""


class Frame:
    """One frame in a template, possibly containing others."""

    def __init__(self, name, width, height, children=()):
        self.name = name
        self.width = width
        self.height = height
        self.children = list(children)


class Template:
    """A named frame tree."""

    def __init__(self, name, root):
        self.name = name
        self.root = root


REGISTRY = {}


def register(template):
    REGISTRY[template.name] = template
    return template


def named(name):
    try:
        return REGISTRY[name]
    except KeyError:
        raise UnknownTemplate(name) from None


def names():
    return list(REGISTRY)
