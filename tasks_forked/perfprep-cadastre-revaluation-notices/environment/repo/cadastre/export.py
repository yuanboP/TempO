"""Flat-file export of a signed-off roll."""

HEADER = "pid,address,zone,value,band"


def to_rows(roll):
    index = roll.index()
    return [
        (parcel.pid, parcel.address, parcel.zone_code, parcel.assessed_value, index.label_of(parcel.pid))
        for parcel in roll.parcels
    ]


def to_csv(roll):
    lines = [HEADER]
    for pid, address, zone, value, band in to_rows(roll):
        lines.append("{0},{1},{2},{3},{4}".format(pid, address.replace(",", " "), zone, value, band))
    return "\n".join(lines)
