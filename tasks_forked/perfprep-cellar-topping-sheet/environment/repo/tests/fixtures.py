"""Shared cask rows for the tests."""

from barrelhouse.feed import DictController, ManifestFeed
from barrelhouse.registry import CaskRegistry

ROWS = [
    dict(code="A-01", vintage=2019, litres=225, ullage_mm=2, last_topped_day=118, rack="north"),
    dict(code="A-02", vintage=2019, litres=225, ullage_mm=7, last_topped_day=112, rack="north"),
    dict(code="A-03", vintage=2018, litres=228, ullage_mm=13, last_topped_day=100, rack="north"),
    dict(code="B-01", vintage=2020, litres=225, ullage_mm=21, last_topped_day=96, rack="south"),
    dict(code="B-02", vintage=2020, litres=300, ullage_mm=0, last_topped_day=110, rack="south"),
    dict(code="B-03", vintage=2017, litres=225, ullage_mm=4, last_topped_day=84, rack="south"),
]

DAY = 120


def build_registry(rows=None):
    return CaskRegistry(ManifestFeed(DictController(ROWS if rows is None else rows)))
