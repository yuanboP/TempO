"""Break copy to a measure using the live case widths."""

from __future__ import annotations


def wrap_copy(text, measure_pts, type_case, style):
    words = text.split()
    if not words:
        return []
    lines = []
    current = []
    current_w = 0.0
    space_w = type_case.width_pts(" ", style)
    for word in words:
        word_w = type_case.text_width_pts(word, style)
        added = word_w if not current else space_w + word_w
        if current and current_w + added > measure_pts:
            lines.append(" ".join(current))
            current = [word]
            current_w = word_w
        else:
            current.append(word)
            current_w += added
    if current:
        lines.append(" ".join(current))
    return lines
