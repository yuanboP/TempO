"""Counter enquiries. A ratepayer walks in and asks about one parcel."""

from .query import adjusted_value, band_for


def answer(roll, parcel):
    return "{0} is in band {1} at an adjusted value of {2:.0f}".format(
        parcel.pid, band_for(roll, parcel), adjusted_value(roll, parcel)
    )


def answer_by_pid(roll, pid):
    return answer(roll, roll.parcel(pid))
