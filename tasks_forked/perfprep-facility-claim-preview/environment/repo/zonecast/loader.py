"""Reading a rule sheet into a registry."""

from . import pattern
from .bindings import Registry, Rule

REQUIRED = ("pattern", "handler")


class SheetError(ValueError):
    """Raised when a rule sheet cannot be read."""


def read_rule(entry):
    """Turn one mapping from a sheet into a :class:`Rule`."""
    if not isinstance(entry, dict):
        raise SheetError("each rule must be a mapping, got %r" % (type(entry).__name__,))
    for key in REQUIRED:
        if not entry.get(key):
            raise SheetError("rule is missing %r: %r" % (key, entry))
    unknown = set(entry) - {"pattern", "handler", "channel", "note", "example"}
    if unknown:
        raise SheetError("rule has unknown keys %s" % (", ".join(sorted(unknown)),))
    if not pattern.is_pattern(entry["pattern"]):
        raise SheetError("rule has an unusable pattern: %r" % (entry["pattern"],))
    return Rule(
        pattern=entry["pattern"],
        handler=entry["handler"],
        channel=entry.get("channel", "default"),
        note=entry.get("note", ""),
        example=entry.get("example"),
    )


def check_examples(rules):
    """Every rule that carries an example must claim its own example.

    Returns the list of complaints, empty when the sheet is self consistent.
    """
    complaints = []
    for rule in rules:
        if not rule.example:
            continue
        if pattern.capture(rule.pattern, rule.example) is None:
            complaints.append(
                "%r does not claim its example %r" % (rule.pattern, rule.example)
            )
    return complaints


def load_sheet(doc):
    """Build a :class:`Registry` from ``{"rules": [...]}``."""
    if not isinstance(doc, dict) or "rules" not in doc:
        raise SheetError("a sheet needs a 'rules' list")
    rules = [read_rule(entry) for entry in doc["rules"]]
    complaints = check_examples(rules)
    if complaints:
        raise SheetError("; ".join(complaints))
    registry = Registry()
    registry.extend(rules)
    return registry
