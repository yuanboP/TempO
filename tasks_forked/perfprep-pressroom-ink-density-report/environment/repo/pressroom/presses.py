"""Machine specifications for the sheetfed line."""


PRESSES = {
    "kba-105": {"gain": 0.18, "anilox": 4.2, "units": 6},
    "heidel-xl": {"gain": 0.11, "anilox": 3.4, "units": 8},
    "roland-700": {"gain": 0.23, "anilox": 5.1, "units": 5},
}


class UnknownPress(KeyError):
    """Raised when a job names a machine that is not on the floor."""


def spec(press_id):
    try:
        return PRESSES[press_id]
    except KeyError:
        raise UnknownPress(press_id)


def ids():
    return sorted(PRESSES)
