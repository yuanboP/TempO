"""Reading-room terminal: answers one question at a time."""

from . import lookup


def answer(volume, question):
    """Answer a single reader question about a volume."""
    kind, _, argument = question.partition(":")
    kind = kind.strip()
    argument = argument.strip()
    if kind == "folio":
        folio = lookup.position_of(volume, argument)
        if folio is None:
            return "not in %s" % volume.shelfmark
        return "f. %d" % folio
    if kind == "present":
        return "yes" if lookup.leaf_in_volume(volume, argument) else "no"
    if kind == "binding":
        return volume.binding
    return "no such question"
