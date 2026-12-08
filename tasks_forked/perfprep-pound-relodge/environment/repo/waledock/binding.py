from dataclasses import dataclass
from typing import Dict, List, Tuple

from waledock.circulars import Circular, GaugeLog


@dataclass(frozen=True)
class StaffSample:
    minute: int
    water: float
    station: str


@dataclass(frozen=True)
class SillPost:
    pound_id: str
    water: float
    n_samples: int
    stations: Tuple[str, ...]


@dataclass(frozen=True)
class SillBook:
    circular_id: str
    posts: Dict[str, SillPost]
    chamber_beam: float
    chamber_length: float

    def post(self, pound_id: str) -> SillPost:
        try:
            return self.posts[pound_id]
        except KeyError:
            from waledock.types import UnknownPound

            raise UnknownPound(pound_id)


def _interpolate(t0: int, v0: float, t1: int, v1: float, t: int) -> float:
    if t1 == t0:
        return v0
    frac = (t - t0) / float(t1 - t0)
    return v0 + frac * (v1 - v0)


def _unfold_gauge(log: GaugeLog, interval: int, horizon: int, datum_offset: float) -> List[StaffSample]:
    readings = list(log.readings)
    if not readings:
        return []
    readings.sort(key=lambda pair: pair[0])
    samples: List[StaffSample] = []
    minute = 0
    idx = 0
    while minute <= horizon:
        while idx + 1 < len(readings) and readings[idx + 1][0] <= minute:
            idx += 1
        if minute <= readings[0][0]:
            mark = readings[0][1]
        elif minute >= readings[-1][0]:
            mark = readings[-1][1]
        else:
            t0, v0 = readings[idx]
            t1, v1 = readings[idx + 1]
            mark = _interpolate(t0, v0, t1, v1, minute)
        samples.append(StaffSample(minute=minute, water=mark + datum_offset, station=log.station))
        minute += interval
    return samples


def bind_circular(circular: Circular) -> SillBook:
    posts: Dict[str, SillPost] = {}
    for spec in circular.pounds:
        gathered: List[StaffSample] = []
        stations: List[str] = []
        for log in spec.gauges:
            stations.append(log.station)
            unfolded = _unfold_gauge(
                log,
                circular.interval_minutes,
                circular.horizon_minutes,
                spec.datum_offset,
            )
            gathered.extend(unfolded)
        if not gathered:
            water = spec.datum_offset
        else:
            water = min(sample.water for sample in gathered)
        notch = circular.plate.notch.get(spec.id, 0.0)
        posts[spec.id] = SillPost(
            pound_id=spec.id,
            water=water + notch,
            n_samples=len(gathered),
            stations=tuple(stations),
        )
    return SillBook(
        circular_id=circular.id,
        posts=posts,
        chamber_beam=circular.plate.chamber_beam,
        chamber_length=circular.plate.chamber_length,
    )
