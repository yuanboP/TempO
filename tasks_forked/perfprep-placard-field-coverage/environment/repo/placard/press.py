"""Turning plate records into printable text."""

from . import registry


def _emit(blocks, values, lines, indent):
    pad = "  " * indent
    for block in blocks:
        if block.kind == "text":
            lines.append(pad + block.value)
        elif block.kind == "rule":
            lines.append(pad + "-" * 24)
        elif block.kind == "field":
            raw = str(values.get(block.value, "")).strip()
            text = raw if raw else "--"
            if block.emphasis:
                text = text.upper()
            if block.width:
                text = text[: block.width].ljust(block.width)
            lines.append(pad + block.value + ": " + text)
        elif block.kind == "group":
            lines.append(pad + "[" + block.value + "]")
            _emit(block.children, values, lines, indent + 1)
    return lines


def render_plate(plate):
    """Render one plate record."""
    entry = registry.compiled(plate["stock"])
    return "\n".join(_emit(entry.sheet.blocks, plate.get("values", {}), [], 0))


def render_run(run):
    return [render_plate(plate) for plate in run]
