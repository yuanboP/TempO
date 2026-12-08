"""Intake desk: accepting a submitted cut sheet into the catalogue.

A pattern is typed up once, checked once, and filed once.  Everything after
that happens on the shop floor.
"""

from . import grammar, layout
from .catalog import Pattern


class RejectedSubmission(ValueError):
    """Raised when a submitted cut sheet cannot be filed."""


def plan_from_key(catalog, key):
    """The cutting plan described by the pattern filed under *key*."""
    pattern = catalog.require(key)
    return layout.build_plan(
        grammar.parse_cutsheet(pattern.source), pattern.bolt_width_mm
    )


def submit(catalog, key, name, bolt_width_mm, source):
    """Check a submitted cut sheet and file it under *key*."""
    if catalog.has(key):
        revision = catalog.require(key).revision + 1
    else:
        revision = 1

    previous = catalog.require(key) if catalog.has(key) else None
    candidate = Pattern(
        key=key,
        name=name,
        bolt_width_mm=bolt_width_mm,
        source=source,
        revision=revision,
    )
    catalog.file(candidate)
    layout.forget(key)
    try:
        plan_from_key(catalog, key)
    except (grammar.CutsheetError, layout.LayoutError) as exc:
        if previous is None:
            del catalog._patterns[key]
        else:
            catalog.file(previous)
        raise RejectedSubmission(str(exc))
    return candidate


def withdraw(catalog, key):
    """Remove a filed pattern and any plan held against it."""
    pattern = catalog.require(key)
    del catalog._patterns[key]
    layout.forget(key)
    return pattern
