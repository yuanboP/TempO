
"""The press queue."""

from .layouts import for_name


def impose(name, documents):
    """Place a run of documents onto one template's plate."""
    layout = for_name(name)
    out = []
    for doc in documents:
        placed = {}
        for frame, box in layout.boxes.items():
            if frame in doc:
                placed[frame] = (box[0], box[1], doc[frame])
        out.append(placed)
    return out


def sheet_area(name):
    return for_name(name).area()
