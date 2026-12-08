GRADES = (
    "no.2-plain",
    "no.4-tarred",
    "no.6-light",
    "duck-12",
)


def check_grade(name):
    if name not in GRADES:
        raise ValueError("unknown canvas grade: %r" % (name,))
    return name
