"""The evening round: berths and bills in one pass."""

from .berths import assign_berths, spare_berths
from .classes import ClassRegister
from .tariff import nightly_charges, takings


def evening_run(vessels):
    """Everything the duty officer reads out at eight o'clock."""
    register = ClassRegister()
    return {
        "berths": assign_berths(vessels, register),
        "spare": spare_berths(vessels, register),
        "charges": nightly_charges(vessels, register),
        "takings": takings(vessels, register),
    }
