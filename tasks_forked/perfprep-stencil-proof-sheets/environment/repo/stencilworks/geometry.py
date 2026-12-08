# Panel and glyph geometry.
#
# A glyph is a solid rectangle of vinyl at an offset inside its panel.
# Panels are described in the shop's job files as plain dicts.


class Glyph(object):
    __slots__ = ("mark", "x", "y", "w", "h")

    def __init__(self, mark, x, y, w, h):
        self.mark = mark
        self.x = int(x)
        self.y = int(y)
        self.w = int(w)
        self.h = int(h)

    def cells(self, width, height):
        # Yield the flat cell indices this glyph covers on a width x height bed.
        for row in range(self.y, min(self.y + self.h, height)):
            base = row * width
            for col in range(self.x, min(self.x + self.w, width)):
                yield base + col

    def area(self):
        return self.w * self.h

    def __repr__(self):
        return "Glyph(%r, %d, %d, %d, %d)" % (self.mark, self.x, self.y, self.w, self.h)


class Panel(object):
    __slots__ = ("name", "width", "height", "glyphs")

    def __init__(self, name, width, height, glyphs=None):
        self.name = name
        self.width = int(width)
        self.height = int(height)
        self.glyphs = list(glyphs or ())

    def add(self, glyph):
        self.glyphs.append(glyph)
        return self

    def size(self):
        return (self.width, self.height)

    def cell_count(self):
        return self.width * self.height

    def __repr__(self):
        return "Panel(%r, %d, %d, %d glyphs)" % (
            self.name,
            self.width,
            self.height,
            len(self.glyphs),
        )


def panel_from_spec(spec):
    # Build a Panel from a job-file dict.
    glyphs = [
        Glyph(g["mark"], g["x"], g["y"], g["w"], g["h"]) for g in spec.get("glyphs", ())
    ]
    return Panel(spec["name"], spec["width"], spec["height"], glyphs)


def sort_key(panel):
    # Panels are cut widest-first so the plotter head travels less.
    return (-panel.width, -panel.height, panel.name)
