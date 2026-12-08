"""Operator-facing detail cards."""

from .lookup import variety_record


def variety_card(session, code):
    """Build the detail card shown when an operator opens one variety."""
    record = variety_record(session, code)
    return {
        "code": record.code,
        "name": record.name,
        "chill_hours": record.chill_hours,
        "pollen_group": record.pollen_group,
        "planted_blocks": sorted(
            block.block_id for block in session.blocks if block.variety == code
        ),
    }
