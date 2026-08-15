"""Greedy paragraph shaper."""

from quire.metrics import load_metrics


def shape_paragraph(text, font, size, max_width):
    """Break text into lines that fit within max_width points."""
    metrics = load_metrics(font)
    space = metrics.advance(" ", size)
    lines = []
    current = []
    used = 0.0
    for word in text.split():
        width = metrics.advance(word, size)
        if current and used + space + width > max_width:
            lines.append(" ".join(current))
            current = [word]
            used = width
        else:
            used += width if not current else space + width
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines


def paragraph_height(text, font, size, max_width, leading):
    """Return the vertical space the shaped paragraph occupies."""
    return len(shape_paragraph(text, font, size, max_width)) * leading
