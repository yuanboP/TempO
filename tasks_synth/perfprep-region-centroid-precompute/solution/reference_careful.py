
"""Careful reference: the label anchor is the centre, and it is already worked out."""

import pathlib

SRC = pathlib.Path("geoindex/atlas.py")

ADDITION = '''
    def nearest(self, point):
        """The name of the region whose centre is closest to this point."""
        best = None
        best_distance = None
        for region in self.regions:
            d = distance(self.anchors.of(region), point)
            if best_distance is None or d < best_distance:
                best = region.name
                best_distance = d
        return best

'''

text = SRC.read_text()
SRC.write_text(text.replace("    def span_between(self, first, second):",
                            ADDITION + "    def span_between(self, first, second):"))
