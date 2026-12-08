"""Single-code catalogue resolution."""


def variety_record(session, code):
    """Return the catalogue record registered under ``code``.

    Raises ``KeyError`` when the catalogue carries no such code.
    """
    return session.link.pull_manifest()[code]


def variety_name(session, code):
    """Return the display name registered under ``code``."""
    return variety_record(session, code).name
