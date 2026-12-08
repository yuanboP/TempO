PALE = "pale"
AMBER = "amber"
PORTER = "porter"

KNOWN = (PALE, AMBER, PORTER)


def known(grade):
    return grade in KNOWN
