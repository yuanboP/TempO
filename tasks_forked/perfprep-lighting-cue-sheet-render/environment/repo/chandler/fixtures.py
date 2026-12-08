"""A small house rig used by the tests and the demo sheets."""

from .rig import Fixture, Rig

HOUSE = {
    "fresnel-1": Fixture("fresnel-1", 650.0, "amber-04"),
    "fresnel-2": Fixture("fresnel-2", 650.0, "amber-09"),
    "par-64": Fixture("par-64", 1000.0, "rose-17"),
    "profile-l": Fixture("profile-l", 750.0, "cyan-06"),
    "profile-r": Fixture("profile-r", 750.0, "cyan-21"),
    "cyc-wash": Fixture("cyc-wash", 1200.0, "moss-12"),
    "followspot": Fixture("followspot", 1500.0, "ivory-30"),
    "backlight": Fixture("backlight", 575.0, "slate-08"),
}


def house_rig(profile_name="led-array"):
    return Rig.load(profile_name, HOUSE)
