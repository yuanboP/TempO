
"""Deriving a layout from a template."""

from .templates import named


class Layout:
    """Where every frame of a template sits."""

    def __init__(self, template_name, boxes):
        self.template = template_name
        self.boxes = boxes

    def box(self, frame_name):
        return self.boxes.get(frame_name)

    def frames(self):
        return list(self.boxes)

    def area(self):
        return sum(w * h for _, _, w, h in self.boxes.values())


def derive(template):
    """Walk a template's frames and work out where each one sits."""
    boxes = {}

    def walk(frame, x, y):
        boxes[frame.name] = (x, y, frame.width, frame.height)
        cursor = y
        for child in frame.children:
            walk(child, x + 4, cursor + 4)
            cursor += child.height + 4

    walk(template.root, 0, 0)
    return Layout(template.name, boxes)


_cache = {}


def for_template(template):
    """The derived layout for a template, worked out once per template."""
    got = _cache.get(template.name)
    if got is None:
        got = derive(template)
        _cache[template.name] = got
    return got


def for_name(name):
    return for_template(named(name))
