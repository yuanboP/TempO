"""Shared fixtures for the test suite."""

from moorage.records import Berth, CallRequest
from moorage.quay import Quay

WALL = [
    Berth("A-01", 100.0, 10.0, ("shore_power",), "standard"),
    Berth("A-02", 150.0, 12.0, ("shore_power", "crane"), "standard"),
    Berth("A-03", 80.0, 8.0, (), "standard"),
    Berth("B-01", 200.0, 14.0, ("bunkering",), "cell"),
    Berth("B-02", 120.0, 9.0, ("potable_water", "rope_gang"), "arch"),
]


def sample_quay():
    return Quay("North Wall", WALL)


def sample_requests():
    return [
        CallRequest("Auk", 90.0, 9.0, (), arrival=1),
        CallRequest("Brant", 70.0, 7.0, (), arrival=2),
        CallRequest("Coot", 140.0, 11.0, ("crane",), arrival=3),
        CallRequest("Dove", 60.0, 6.0, ("water",), arrival=4),
    ]
