# Cue lines and the sheet the board operator works from.

from dataclasses import dataclass

from .lookup import resolve_tint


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
