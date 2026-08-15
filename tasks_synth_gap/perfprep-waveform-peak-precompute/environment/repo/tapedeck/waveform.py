"""Waveform rendering."""


def column_heights(clip, width, height):
    """Pixel heights for a width-column waveform strip."""
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    bars = clip.bars
    if not bars:
        return [0] * width
    heights = []
    per = len(bars) / width
    for col in range(width):
        lo = int(col * per)
        hi = max(lo + 1, int((col + 1) * per))
        tallest = max(bars[lo:hi], default=0.0)
        heights.append(min(height, int(round(tallest * height))))
    return heights


def ascii_strip(clip, width=64, height=8):
    """Render the waveform as text rows."""
    heights = column_heights(clip, width, height)
    rows = []
    for row in range(height, 0, -1):
        rows.append("".join("#" if h >= row else " " for h in heights))
    return "\n".join(rows)
