"""Slot audits for sheets that are about to go to the cutter."""

from . import catalog
from .prepared import prepared_sheet


def slots_for(sheet_name):
    """Every slot the sheet references, sorted."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    return sheet.slots


def missing_slots(sheet_name, values):
    """Slots the sheet needs that ``values`` does not supply."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    return tuple(slot for slot in sheet.slots if slot not in values)


def sheets_using(slot):
    """Catalog sheets that reference ``slot``."""
    found = []
    for name in catalog.sheet_names():
        revision = catalog.revision(name)
        sheet = prepared_sheet(name, revision)
        if slot in sheet.slots:
            found.append(name)
    return tuple(found)
