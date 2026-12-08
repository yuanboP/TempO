"""Extents: how much aluminium a sheet needs before anything is cut."""

from . import catalog
from .prepared import prepared_sheet
from .render import panel_width


def panel_extents(sheet_name):
    """Map every panel name to its ``(width, rows)`` extent."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    extents = {}
    for panel in sheet.tree.panels:
        extents[panel.name] = (panel_width(panel), len(panel.items))
    return extents


def sheet_extent(sheet_name):
    """The ``(width, rows)`` extent of the whole sheet."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    width = 0
    rows = 0
    for panel in sheet.tree.panels:
        width = max(width, panel_width(panel))
        rows += len(panel.items)
    return (width, rows)


def panel_order(sheet_name):
    """Panel names, top to bottom."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    return tuple(panel.name for panel in sheet.tree.panels)
