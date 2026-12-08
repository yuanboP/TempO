from .pipes import Pipe


def iter_pipes(unit):
    if isinstance(unit, Pipe):
        yield unit
        return
    for member in unit.members:
        yield from iter_pipes(member)


def walk_enclosures(unit):
    if isinstance(unit, Pipe):
        return
    yield unit
    for member in unit.members:
        yield from walk_enclosures(member)


def enclosure_kind(unit):
    return type(unit).__name__.lower()
