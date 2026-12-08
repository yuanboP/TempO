from cordage.catalog import fibre_grade
from cordage.types import YarnSample


def lot_from_heckle(prefix, diameters, fibre="hemp"):
    fibre_grade(fibre)
    return [
        YarnSample("%s-%02d" % (prefix, index), float(diameter), fibre)
        for index, diameter in enumerate(diameters)
    ]


def mean_diameter(samples):
    if not samples:
        return 0.0
    return round(sum(sample.diameter_mm for sample in samples) / len(samples), 3)
