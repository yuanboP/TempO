"""Kiln models the workshop owns."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Kiln:
    kiln_id: str
    name: str
    chamber_litres: int
    element_zones: int
    element_watts: tuple


KILNS = {
    "sk-1210": Kiln("sk-1210", "Stoneware 1210", 128, 3, (2600, 2400, 2200)),
    "gt-9": Kiln("gt-9", "Glaze Table 9", 64, 2, (1800, 1650)),
    "bx-40": Kiln("bx-40", "Bisque Box 40", 210, 4, (3100, 3000, 2900, 2700)),
}


class UnknownKiln(KeyError):
    pass


def get_kiln(kiln_id):
    try:
        return KILNS[kiln_id]
    except KeyError:
        raise UnknownKiln(kiln_id)


def zone_labels(kiln):
    return tuple("z%d" % (i + 1) for i in range(kiln.element_zones))
