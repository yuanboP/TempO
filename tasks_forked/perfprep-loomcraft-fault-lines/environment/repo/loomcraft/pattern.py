"""What a mill wants to call the quantities a loom reports."""


class Field(object):
    """One named column of a cloth record."""

    __slots__ = ("name", "label", "unit", "optional")

    def __init__(self, name, label, unit, optional=False):
        self.name = name
        self.label = label
        self.unit = unit
        self.optional = optional

    def __repr__(self):
        return "Field(%r)" % (self.name,)


class Pattern(object):
    """A named set of fields, in weaving-sheet order."""

    def __init__(self, name, fields):
        self.name = name
        self.fields = tuple(fields)

    def __iter__(self):
        return iter(self.fields)

    def field_for_label(self, label):
        for field in self.fields:
            if field.label == label:
                return field
        return None

    def required(self):
        return tuple([f for f in self.fields if not f.optional])
