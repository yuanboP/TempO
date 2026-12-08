"""Stamps used to prove which schedule text an assessment came from."""

from . import grammar


def source_stamp(source):
    return grammar.fingerprint(source)


def program_stamp(engine, name):
    program = engine.program_for(name)
    return {
        "schedule": name,
        "title": program.title,
        "stamp": program.stamp,
        "clauses": len(program.clauses),
    }


def registry_stamps(engine):
    return [program_stamp(engine, name) for name in engine.known()]


def drifted(engine, name, source):
    """True when *source* would compile to something other than what is filed."""
    return program_stamp(engine, name)["stamp"] != source_stamp(source)
