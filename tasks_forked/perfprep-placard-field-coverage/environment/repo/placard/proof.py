"""Single plate proofing, used at the bench before a press run."""

from . import layout


def proof_plate(plate):
    """A short summary of one plate, for a bench proof."""
    sheet = layout.sheet_for(plate)
    return {
        "columns": sheet.columns,
        "rules": sheet.rule_count(),
        "groups": sheet.group_names(),
        "fields": sheet.declared_fields(),
    }
