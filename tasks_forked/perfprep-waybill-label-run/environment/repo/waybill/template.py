
"""Label templates."""

import re

SLOT = re.compile(r"\{([a-z0-9_]+)\}")


class MissingSlot(KeyError):
    """Raised when a template slot has no binding."""


class Template:
    """A label template with named slots."""

    def __init__(self, name, text):
        self.name = name
        self.text = text
        self.slots = SLOT.findall(text)

    def render(self, values):
        """Fill the template from a map of slot values."""
        out = self.text
        for slot in self.slots:
            if slot not in values:
                raise MissingSlot(slot)
            out = out.replace("{" + slot + "}", str(values[slot]))
        return out

    def __repr__(self):
        return f"Template({self.name!r})"
