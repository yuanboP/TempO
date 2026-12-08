"""Booking bookkeeping for the studio's kiln bays."""

from dataclasses import dataclass

from .registry import ProfileRegistry


@dataclass(frozen=True)
class Booking:
    piece_id: str
    profile: str
    bay: str
    day: int


class Scheduler:
    """Holds the bookings the studio has taken and answers questions about them."""

    def __init__(self, bookings, registry=None):
        self._bookings = list(bookings)
        self._registry = registry if registry is not None else ProfileRegistry()

    def bookings(self):
        return list(self._bookings)

    def add(self, booking):
        self._bookings.append(booking)

    def day_plan(self, day):
        """Bookings on one day, longest firing first."""
        rows = []
        for booking in self._bookings:
            if booking.day != day:
                continue
            if not self._registry.known(booking.profile):
                continue
            curve = self._registry.curve(booking.profile)
            rows.append((booking.piece_id, curve.total_minutes))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    def bay_load(self, bay):
        """Total firing minutes booked into one bay."""
        minutes = 0
        for booking in self._bookings:
            if booking.bay != bay:
                continue
            if not self._registry.known(booking.profile):
                continue
            minutes += self._registry.curve(booking.profile).total_minutes
        return minutes

    def overruns(self, limit_minutes):
        """Piece ids whose firing runs past a shift limit."""
        late = []
        for booking in self._bookings:
            if not self._registry.known(booking.profile):
                continue
            if self._registry.curve(booking.profile).total_minutes > limit_minutes:
                late.append(booking.piece_id)
        late.sort()
        return late

    def unknown_profiles(self):
        names = set()
        for booking in self._bookings:
            if not self._registry.known(booking.profile):
                names.add(booking.profile)
        return sorted(names)
