"""Paper grades carried by the pressroom."""


GRADES = {
    "gloss-90": {"absorbency": 0.12, "caliper": 0.090, "whiteness": 0.94},
    "matte-120": {"absorbency": 0.31, "caliper": 0.130, "whiteness": 0.88},
    "uncoated-80": {"absorbency": 0.47, "caliper": 0.101, "whiteness": 0.81},
    "board-250": {"absorbency": 0.22, "caliper": 0.280, "whiteness": 0.86},
}


class UnknownStock(KeyError):
    """Raised when a job names a grade the pressroom does not carry."""


def grade(code):
    try:
        return GRADES[code]
    except KeyError:
        raise UnknownStock(code)


def codes():
    return sorted(GRADES)
