from lockbook.chamber import ChamberLog
from lockbook.passage import Passage


POOLS = ("North Basin", "East Cut", "Weir Arm", "South Reach")
FLAGS = ("NL", "BE", "DE", "FR")


def day_log():
    log = ChamberLog()
    specs = [
        ("Hera", "North Basin", "NL", 2.4, 12, 80.0),
        ("Hera-2", " north basin ", "NL", 1.8, 4, 40.0),
        ("Lys", "East Cut", "BE", 3.1, 20, 120.5),
        ("Lys-2", "EAST CUT", "BE", 2.0, 8, 55.0),
        ("Main", "Weir Arm", "DE", 1.2, 30, 10.0),
        ("Seine", "South Reach", "FR", 2.8, 6, 95.5),
        ("Seine-2", "south   reach", "FR", 2.8, 9, 15.0),
        ("Yssel", "NORTH BASIN", "NL", 0.9, 18, 5.5),
    ]
    for spec in specs:
        log.add(Passage(*spec))
    return log
