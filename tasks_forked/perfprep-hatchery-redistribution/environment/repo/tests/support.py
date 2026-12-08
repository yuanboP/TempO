"""Shared fixtures for the alevin test suite."""

from alevin.facility import Facility, Hall, Tank

HALLS = [
    Hall("north", "North rearing hall"),
    Hall("south", "South rearing hall"),
    Hall("weir", "Weir house"),
]


def build_facility(per_hall=4, capacity=1000):
    facility = Facility("Braewood", halls=HALLS)
    for hall in HALLS:
        for index in range(per_hall):
            code = "%s-%02d" % (hall.code[:1].upper(), index + 1)
            population = 200 + (index * 150)
            facility.add_tank(
                Tank(
                    code,
                    hall.code,
                    capacity,
                    population=population,
                    cohort="%s-24" % hall.code,
                )
            )
    return facility
