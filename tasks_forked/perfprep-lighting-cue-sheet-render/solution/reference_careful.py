#!/usr/bin/env python3
import io, os

CUES = """# Cue lines and the sheet the board operator works from.

from dataclasses import dataclass

from .errors import UnknownTint
from .levels import clamp_level, watt_draw
from .lookup import resolve_tint
from .rows import RenderedRow


@dataclass(frozen=True)
class CueLine:
    cue: str
    fixture: str
    tint: str
    level: int


class CueSheet:
    def __init__(self, rig, lines):
        self.rig = rig
        self.lines = list(lines)

    def spot_check(self, tint):
        # Operator types a tint at the prompt to see what it looks like.
        return resolve_tint(self.rig.profile_name, tint).hex

    def fixtures(self):
        return sorted({line.fixture for line in self.lines})

    def cues(self):
        seen = []
        for line in self.lines:
            if line.cue not in seen:
                seen.append(line.cue)
        return seen

    def lines_for(self, cue):
        return [line for line in self.lines if line.cue == cue]

    def render(self):
        gamut = self.rig.gamut
        rows = []
        for line in self.lines:
            swatch = gamut.get(line.tint)
            if swatch is None:
                raise UnknownTint(line.tint)
            level = clamp_level(line.level)
            rated = self.rig.watts_for(line.fixture)
            rows.append(RenderedRow(
                cue=line.cue,
                fixture=line.fixture,
                tint=line.tint,
                hex=swatch.hex,
                level=level,
                watts=round(watt_draw(rated, level), 2),
            ))
        return rows
"""

path = os.path.join("chandler", "cues.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(CUES)
print("patched " + path)
