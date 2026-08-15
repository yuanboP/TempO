
"""A template."""

from .parser import parse


class Template:
    """One template, ready to be applied to a context."""

    def __init__(self, source):
        self.source = source
        self.nodes = parse(source)

    def apply(self, context):
        """Fill this template from a context."""
        out = []
        for kind, value in self.nodes:
            if kind == "text":
                out.append(value)
            else:
                out.append(str(context.get(value, "")))
        return "".join(out)

    def slots(self):
        """The placeholder names this template uses, in order."""
        return [value for kind, value in self.nodes if kind == "slot"]

    def __repr__(self):
        return f"Template({self.source!r})"
