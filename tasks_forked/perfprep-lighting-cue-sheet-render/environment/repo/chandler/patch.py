"""The patch sheet: where every fixture sits when the rig comes up."""

from .levels import clamp_level, watt_draw
from .rows import RenderedRow


def patch_report(rig):
    gamut = rig.gamut
    rows = []
    for name in rig.fixture_names():
        fixture = rig.fixtures[name]
        swatch = gamut[fixture.home_tint]
        level = clamp_level(100)
        rows.append(RenderedRow(
            cue="HOME",
            fixture=name,
            tint=fixture.home_tint,
            hex=swatch.hex,
            level=level,
            watts=round(watt_draw(fixture.watts, level), 2),
        ))
    return rows
