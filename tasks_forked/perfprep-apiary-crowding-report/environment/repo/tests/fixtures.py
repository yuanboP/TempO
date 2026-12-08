"""Yards used by the tests."""

from apiary.yard import Hive, Yard


def small_yard():
    """A six hive yard with one queen the registry has never heard of."""
    yard = Yard("Hollow Beck")
    yard.add(Hive("HB-01", "QR-0001", brood_frames=7))
    yard.add(Hive("HB-02", "QR-0007", brood_frames=6))
    yard.add(Hive("HB-03", "QR-0002", brood_frames=4, temper="testy"))
    yard.add(Hive("HB-04", "QR-0013", brood_frames=9))
    yard.add(Hive("HB-05", "QR-8801", brood_frames=8))
    yard.add(Hive("HB-06", "QR-0003", brood_frames=5))
    return yard
