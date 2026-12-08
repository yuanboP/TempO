"""Library level checks run when a library is assembled."""

from . import grammar

RESERVED = frozenset({"self", "print", "class"})


def check_plate(source):
    """Return the complaints about a single plate source."""
    problems = []
    try:
        keys = grammar.placeholder_names(source)
    except grammar.LayoutError as exc:
        return ["unparsable plate: %s" % (exc,)]
    for key in keys:
        if key in RESERVED:
            problems.append("reserved placeholder key %r" % (key,))
        if len(key) > 40:
            problems.append("placeholder key %r is too long" % (key,))
    return problems


def check_library(library):
    """Return ``{plate name: [complaint, ...]}`` for every plate that has any."""
    report = {}
    for name in library.names():
        problems = check_plate(library.source(name))
        if problems:
            report[name] = problems
    return report
