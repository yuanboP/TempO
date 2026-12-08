"""Front counter: specimens walked in one at a time by a client."""

from .certificate import certify_specimen
from .specimens import Specimen


def walk_in(tag, mass_g, matrix, prep_code, calibration=None):
    """Certify a specimen handed over the counter."""
    specimen = Specimen(tag=tag, mass_g=float(mass_g), matrix=matrix, prep_code=int(prep_code))
    return certify_specimen(specimen, calibration)


def counter_slip(record):
    """One-line slip printed for the client at the counter."""
    mark = "FLAG" if record["flagged"] else "OK"
    return "%s %s %.3f g/t [%s]" % (record["tag"], record["matrix"], record["grade"], mark)
