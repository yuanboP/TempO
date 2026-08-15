
"""Naive reference: ask the shape module for each region's centre.

Correct, one call, correctly named -- and it walks every polygon on every query.
"""

import pathlib

SRC = pathlib.Path("geoindex/atlas.py")

ADDITION = '''
    def nearest(self, point):
        """The name of the region whose centre is closest to this point."""
        from .shape import centroid_of

        best = None
        best_distance = None
        for region in self.regions:
            d = distance(centroid_of(region.polygon), point)
            if best_distance is None or d < best_distance:
                best = region.name
                best_distance = d
        return best

'''

text = SRC.read_text()
SRC.write_text(text.replace("    def span_between(self, first, second):",
                            ADDITION + "    def span_between(self, first, second):"))
