"""Shared sample inventory for the tests."""

from cellar.model import Bottle

SAMPLE = [
    Bottle("t01", "A", 1, "Cotes du Rhone", "Gigondas", 2016),
    Bottle("t02", "A", 2, "cotes-du-rhone", "gigondas", 2018),
    Bottle("t03", "A", 3, "Burgundy", "St Aubin", 2019),
    Bottle("t04", "B", 1, "Burgundy", "Saint Aubin", 2015),
    Bottle("t05", "B", 2, "Loire", "Chinon", None),
    Bottle("t06", "B", 9, "Loire", "Chinon", 2020, 1500),
    Bottle("t07", "C", 4, "Burgundy", "Mt Rachet", 2012, 3000),
]
