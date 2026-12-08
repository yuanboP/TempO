"""Stock heats the yard keeps on file for drill and demonstration."""

from .bench import AssayBench
from .heats import Heat, Ingot

STOCK_COUPONS = {
    "R-101": {"Fe": 97.40, "C": 0.32, "Mn": 0.61, "S": 0.021, "Cu": 0.12},
    "R-102": {"Fe": 96.80, "C": 0.29, "Mn": 0.58, "S": 0.091, "Cu": 0.44},
    "R-103": {"Fe": 98.10, "C": 0.18, "Mn": 0.55, "P": 0.041},
    "R-104": {"Fe": 97.05, "C": 0.35, "Mn": 0.64, "Sn": 0.031},
}

STOCK_HEAT = Heat(
    number="H-4471",
    grade="B240",
    master_sample="R-101",
    ingots=(
        Ingot(tag="A01", mould="M11", sample_id="R-101"),
        Ingot(tag="A02", mould="M12", sample_id="R-102"),
        Ingot(tag="A03", mould="M13", sample_id="R-103"),
        Ingot(tag="A04", mould="M14", sample_id="R-901"),
    ),
)


def stock_bench():
    return AssayBench(STOCK_COUPONS)
