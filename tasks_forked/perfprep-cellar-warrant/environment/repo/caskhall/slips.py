from .errors import BadSlip


REQUIRED_SLIP_KEYS = (
    "cellar",
    "aisle",
    "cask_no",
    "stated_gallons",
    "wet_inches",
)


class PreparedSlip(object):
    __slots__ = (
        "cellar",
        "aisle",
        "cask_no",
        "stated_gallons",
        "wet_inches",
    )

    def __init__(self, cellar, aisle, cask_no, stated_gallons, wet_inches):
        self.cellar = cellar
        self.aisle = aisle
        self.cask_no = cask_no
        self.stated_gallons = stated_gallons
        self.wet_inches = wet_inches


class Dip(object):
    __slots__ = (
        "cask_no",
        "cellar",
        "aisle",
        "wet_inches",
        "remaining_gallons",
        "excise_mark",
    )

    def __init__(
        self,
        cask_no,
        cellar,
        aisle,
        wet_inches,
        remaining_gallons,
        excise_mark,
    ):
        self.cask_no = cask_no
        self.cellar = cellar
        self.aisle = aisle
        self.wet_inches = wet_inches
        self.remaining_gallons = remaining_gallons
        self.excise_mark = excise_mark

    def __eq__(self, other):
        if not isinstance(other, Dip):
            return NotImplemented
        return (
            self.cask_no == other.cask_no
            and self.cellar == other.cellar
            and self.aisle == other.aisle
            and self.wet_inches == other.wet_inches
            and self.remaining_gallons == other.remaining_gallons
            and self.excise_mark == other.excise_mark
        )

    def __repr__(self):
        return (
            "Dip(cask_no=%r, cellar=%r, aisle=%r, wet_inches=%r, "
            "remaining_gallons=%r, excise_mark=%r)"
            % (
                self.cask_no,
                self.cellar,
                self.aisle,
                self.wet_inches,
                self.remaining_gallons,
                self.excise_mark,
            )
        )


class Racking(object):
    __slots__ = ("source", "into_cask_no", "gallons")

    def __init__(self, source, into_cask_no, gallons):
        self.source = source
        self.into_cask_no = into_cask_no
        self.gallons = gallons

    def __eq__(self, other):
        if not isinstance(other, Racking):
            return NotImplemented
        return (
            self.source == other.source
            and self.into_cask_no == other.into_cask_no
            and self.gallons == other.gallons
        )


class Vatting(object):
    __slots__ = ("left", "right", "gallons")

    def __init__(self, left, right, gallons):
        self.left = left
        self.right = right
        self.gallons = gallons

    def __eq__(self, other):
        if not isinstance(other, Vatting):
            return NotImplemented
        return (
            self.left == other.left
            and self.right == other.right
            and self.gallons == other.gallons
        )


def parse_slip(slip):
    if not isinstance(slip, dict):
        raise BadSlip("slip must be a dict")
    missing = [key for key in REQUIRED_SLIP_KEYS if key not in slip]
    if missing:
        raise BadSlip("slip missing keys: %s" % ", ".join(missing))

    cellar = slip["cellar"]
    aisle = slip["aisle"]
    cask_no = slip["cask_no"]
    stated = slip["stated_gallons"]
    wet = slip["wet_inches"]

    if not isinstance(cellar, str) or not cellar:
        raise BadSlip("cellar must be a non-empty string")
    if not isinstance(aisle, str) or not aisle:
        raise BadSlip("aisle must be a non-empty string")
    if not isinstance(cask_no, int) or isinstance(cask_no, bool) or cask_no < 1:
        raise BadSlip("cask_no must be a positive integer")
    try:
        stated = float(stated)
    except (TypeError, ValueError):
        raise BadSlip("stated_gallons must be a number")
    if stated <= 0:
        raise BadSlip("stated_gallons must be positive")
    try:
        wet = float(wet)
    except (TypeError, ValueError):
        raise BadSlip("wet_inches must be a number")
    if wet < 0 or wet > 48:
        raise BadSlip("wet_inches must be in [0, 48]")

    return PreparedSlip(cellar, aisle, cask_no, stated, wet)
