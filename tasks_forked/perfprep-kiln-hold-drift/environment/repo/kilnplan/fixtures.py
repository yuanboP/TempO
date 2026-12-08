"""A stock profile and program used by the tests and the demo runner."""

from .profile import load_profile
from .program import Program, Segment

STOCK_PROFILE_DOC = {
    "name": "front-loader-90",
    "wall_mass": 180.0,
    "shelves": [
        {"id": "s1", "mass": 11.5, "height_mm": 60.0},
        {"id": "s2", "mass": 12.25, "height_mm": 200.0},
        {"id": "s3", "mass": 12.0, "height_mm": 340.0},
        {"id": "s4", "mass": 13.75, "height_mm": 480.0},
        {"id": "s5", "mass": 12.5, "height_mm": 620.0},
        {"id": "s6", "mass": 14.0, "height_mm": 760.0},
    ],
    "elements": [
        {"id": "e1", "watts": 1400.0, "height_mm": 90.0},
        {"id": "e2", "watts": 1550.0, "height_mm": 250.0},
        {"id": "e3", "watts": 1550.0, "height_mm": 410.0},
        {"id": "e4", "watts": 1600.0, "height_mm": 570.0},
        {"id": "e5", "watts": 1450.0, "height_mm": 730.0},
    ],
}

_MODES = ("ramp", "ramp", "soak")


def stock_profile():
    """The profile every test fires against."""
    return load_profile(STOCK_PROFILE_DOC)


def stock_program(segment_count=12, profile=None):
    """A bisque-style program of *segment_count* segments."""
    profile = profile or stock_profile()
    shelf_ids = profile.shelf_ids()
    element_ids = profile.element_ids()
    segments = []
    for index in range(segment_count):
        segments.append(
            Segment(
                label="seg-%03d" % index,
                shelf=shelf_ids[index % len(shelf_ids)],
                element=element_ids[index % len(element_ids)],
                mode=_MODES[index % len(_MODES)],
                target_c=120.0 + 9.5 * index,
                hold_minutes=5.0 + 2.5 * (index % 7),
            )
        )
    return Program(name="bisque-%d" % segment_count, ambient_c=18.0, segments=tuple(segments))
