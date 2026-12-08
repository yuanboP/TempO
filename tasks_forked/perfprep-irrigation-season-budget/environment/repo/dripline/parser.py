"""Turns schedule text into a :class:`SchedulePlan`.

The text format is line oriented::

    # spring
    zone north-lawn
      every mon,wed,fri at 06:00 for 25m
      every sat at 19:30 for 40m soak 4
    zone hedge-row
      every tue,thu at 05:45 for 15m

``soak N`` splits the run into ``N`` equal pulses with a ten minute pause
between them so the bed can absorb the water.
"""

from typing import Dict, List

from .model import DAY_ORDER, SchedulePlan, Window, ZonePlan

SOAK_GAP = 10


class ScheduleError(ValueError):
    """Raised when schedule text cannot be understood."""


def _strip(line: str) -> str:
    return line.split("#", 1)[0].rstrip()


def _clock_to_minutes(text: str) -> int:
    parts = text.split(":")
    if len(parts) != 2:
        raise ScheduleError("bad clock %r" % text)
    try:
        hours, minutes = int(parts[0]), int(parts[1])
    except ValueError:
        raise ScheduleError("bad clock %r" % text)
    if not (0 <= hours < 24 and 0 <= minutes < 60):
        raise ScheduleError("clock out of range %r" % text)
    return hours * 60 + minutes


def _duration_to_minutes(text: str) -> int:
    if not text.endswith("m"):
        raise ScheduleError("bad duration %r" % text)
    try:
        value = int(text[:-1])
    except ValueError:
        raise ScheduleError("bad duration %r" % text)
    if value <= 0:
        raise ScheduleError("duration must be positive")
    return value


def _days(text: str) -> List[str]:
    out = []
    for token in text.split(","):
        token = token.strip().lower()
        if token not in DAY_ORDER:
            raise ScheduleError("unknown day %r" % token)
        if token not in out:
            out.append(token)
    return out


def _tokenise(text: str):
    """Yield ``(indented, words)`` for every meaningful line."""
    for raw in text.splitlines():
        line = _strip(raw)
        if not line.strip():
            continue
        yield line[:1].isspace(), line.split()


def _expand(zone: str, day: str, start: int, minutes: int, soak: int) -> List[Window]:
    if soak <= 1:
        return [Window(zone, day, start, minutes)]
    slice_minutes, remainder = divmod(minutes, soak)
    if slice_minutes == 0:
        return [Window(zone, day, start, minutes)]
    pulses = []
    cursor = start
    for index in range(soak):
        span = slice_minutes + (1 if index < remainder else 0)
        pulses.append(Window(zone, day, cursor, span))
        cursor += span + SOAK_GAP
    return pulses


def _read_every(zone: str, words: List[str]) -> List[Window]:
    if len(words) < 6 or words[2] != "at" or words[4] != "for":
        raise ScheduleError("cannot read %r" % " ".join(words))
    soak = 1
    if len(words) >= 8 and words[6] == "soak":
        soak = int(words[7])
    elif len(words) > 6:
        raise ScheduleError("trailing junk in %r" % " ".join(words))
    start = _clock_to_minutes(words[3])
    minutes = _duration_to_minutes(words[5])
    windows: List[Window] = []
    for day in _days(words[1]):
        windows.extend(_expand(zone, day, start, minutes, soak))
    return windows


def parse_schedule(text: str) -> SchedulePlan:
    """Compile *text* into a :class:`SchedulePlan`."""
    windows: List[Window] = []
    zone = None
    for indented, words in _tokenise(text):
        if words[0] == "zone":
            if indented:
                raise ScheduleError("zone header must not be indented")
            if len(words) != 2:
                raise ScheduleError("cannot read %r" % " ".join(words))
            zone = words[1]
            continue
        if zone is None:
            raise ScheduleError("statement before any zone header")
        if words[0] != "every":
            raise ScheduleError("unknown statement %r" % words[0])
        windows.extend(_read_every(zone, words))

    zones: Dict[str, ZonePlan] = {}
    for window in windows:
        zones.setdefault(window.zone, ZonePlan(window.zone)).windows.append(window)
    return SchedulePlan(windows=windows, zones=zones)


def windows_for_zone(source, zone_id: str) -> List[Window]:
    """The windows *source* declares for *zone_id*, in declaration order."""
    return [w for w in parse_schedule(source.text).windows if w.zone == zone_id]


def declared_zone_ids(source) -> List[str]:
    """Every zone id *source* mentions, in declaration order."""
    return list(parse_schedule(source.text).zones)
