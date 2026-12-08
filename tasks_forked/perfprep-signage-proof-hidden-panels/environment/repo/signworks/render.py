"""Turning panels into the lines that get cut into a sign."""

from . import catalog
from .errors import MissingSlot, UnknownPanel
from .grammar import Rule
from .prepared import prepared_sheet

DEFAULT_WIDTH = 32


def panel_width(panel):
    try:
        return int(panel.attrs.get("width", DEFAULT_WIDTH))
    except ValueError:
        return DEFAULT_WIDTH


def _fill(item, values, width):
    text = item.template
    for slot in item.slots:
        if slot not in values:
            raise MissingSlot(slot)
        text = text.replace("{%s}" % slot, str(values[slot]))
    case = item.attrs.get("case")
    if case == "upper":
        text = text.upper()
    elif case == "lower":
        text = text.lower()
    align = item.attrs.get("align", "left")
    if align == "center":
        text = text.center(width).rstrip()
    elif align == "right":
        text = text.rjust(width)
    return text


def render_panels(panels, values):
    """Render ``panels`` in order against ``values``."""
    lines = []
    for panel in panels:
        width = panel_width(panel)
        for item in panel.items:
            if isinstance(item, Rule):
                glyph = item.attrs.get("glyph", "-")
                lines.append((glyph * width)[:width])
            else:
                lines.append(_fill(item, values, width))
    return "\n".join(lines)


def render_sign(sheet_name, values):
    """Render every panel of ``sheet_name``."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    return render_panels(sheet.tree.panels, values)


def render_panel(sheet_name, panel_name, values):
    """Render a single named panel of ``sheet_name``."""
    revision = catalog.revision(sheet_name)
    sheet = prepared_sheet(sheet_name, revision)
    for panel in sheet.tree.panels:
        if panel.name == panel_name:
            return render_panels([panel], values)
    raise UnknownPanel(panel_name)
