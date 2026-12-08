"""The physical shape of a hatchery: halls, tanks and their stock."""

from collections import namedtuple

Hall = namedtuple("Hall", "code name")


def journal_book(hall):
    """The journal book that a hall's movements are written into."""
    return "BK-%s" % str(hall).strip().upper()


class Tank:
    """A single rearing tank."""

    def __init__(self, code, hall, capacity, population=0, cohort=None):
        self.code = code
        self.hall = hall
        self.capacity = capacity
        self.population = population
        self.cohort = cohort

    @property
    def headroom(self):
        return self.capacity - self.population

    @property
    def fill(self):
        if not self.capacity:
            return 0.0
        return self.population / float(self.capacity)

    def __repr__(self):
        return "Tank(%r, hall=%r, population=%r)" % (self.code, self.hall, self.population)


class Facility:
    """A hatchery site."""

    def __init__(self, name, halls=(), tanks=()):
        self.name = name
        self._halls = {}
        self._tanks = {}
        for hall in halls:
            self.add_hall(hall)
        for tank in tanks:
            self.add_tank(tank)

    def add_hall(self, hall):
        self._halls[hall.code] = hall
        return hall

    def add_tank(self, tank):
        if tank.hall not in self._halls:
            raise KeyError("no such hall: %s" % tank.hall)
        self._tanks[tank.code] = tank
        return tank

    def hall(self, code):
        try:
            return self._halls[code]
        except KeyError:
            raise KeyError("no such hall: %s" % code)

    def tank(self, code):
        try:
            return self._tanks[code]
        except KeyError:
            raise KeyError("no such tank: %s" % code)

    def has_tank(self, code):
        return code in self._tanks

    def tanks(self):
        return list(self._tanks.values())

    def tanks_in(self, hall):
        return [t for t in self._tanks.values() if t.hall == hall]

    def population(self):
        return sum(t.population for t in self._tanks.values())
