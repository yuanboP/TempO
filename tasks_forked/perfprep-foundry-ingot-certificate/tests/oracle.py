import sys
import traceback
import unittest

sys.path.insert(0, ".")

THRESHOLD = 4


def verdict(kind, message=""):
    if message:
        print(message)
    print("FAIL({0})".format(kind))
    sys.exit(0)


try:
    import foundry.bench as bench_mod
    from foundry.bench import AssayBench
    from foundry.heats import Heat, Ingot
    from foundry import certs
except Exception:
    traceback.print_exc()
    verdict("correctness", "the package does not import")

if not callable(getattr(certs, "certificate_lines", None)):
    verdict("correctness", "foundry.certs.certificate_lines is missing")

# ---- functional gate ------------------------------------------------------

COUPONS = {
    "R-101": {"Fe": 97.40, "C": 0.32, "Mn": 0.61, "S": 0.021, "Cu": 0.12},
    "R-102": {"Fe": 96.80, "C": 0.29, "Mn": 0.58, "S": 0.091, "Cu": 0.44},
    "R-103": {"Fe": 98.10, "C": 0.18, "Mn": 0.55, "P": 0.041},
}

GATE_HEAT = Heat(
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

EXPECTED = [
    "H-4471/A01 M11 Fe",
    "H-4471/A02 M12 Fe !Cu,S",
    "H-4471/A03 M13 Fe !P",
]

try:
    produced = certs.certificate_lines(AssayBench(COUPONS), GATE_HEAT)
except Exception:
    traceback.print_exc()
    verdict("correctness", "certificate_lines raised")

if list(produced) != EXPECTED:
    verdict(
        "correctness",
        "certificate lines wrong\n  expected: {0}\n  produced: {1}".format(
            EXPECTED, list(produced)
        ),
    )

empty = Heat(number="H-0000", grade="B240", master_sample="R-101")
try:
    if list(certs.certificate_lines(AssayBench(COUPONS), empty)) != []:
        verdict("correctness", "a heat with no ingots must give an empty list")
except Exception:
    traceback.print_exc()
    verdict("correctness", "certificate_lines raised on a heat with no ingots")

suite = unittest.defaultTestLoader.discover(start_dir="tests", top_level_dir=".")
result = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
if not result.wasSuccessful():
    verdict(
        "correctness",
        "the package's own tests no longer pass ({0} failures, {1} errors)".format(
            len(result.failures), len(result.errors)
        ),
    )

# ---- instrumentation, from outside the package ----------------------------

counter = {"n": 0}
original = bench_mod.AssayBench.run_batch


def counted(self, sample_ids):
    counter["n"] += 1
    return original(self, sample_ids)


bench_mod.AssayBench.run_batch = counted

WORKLOAD = 30
bulk = {}
ingots = []
for index in range(WORKLOAD):
    sample_id = "W-{0:03d}".format(index)
    bulk[sample_id] = {
        "Fe": 96.0 + (index % 7) * 0.1,
        "C": 0.20 + (index % 5) * 0.01,
        "Mn": 0.50,
        "S": 0.010 + (index % 4) * 0.010,
        "Cu": 0.10 + (index % 3) * 0.09,
    }
    ingots.append(
        Ingot(
            tag="W{0:03d}".format(index),
            mould="M{0:02d}".format(index % 9),
            sample_id=sample_id,
        )
    )

WORK_HEAT = Heat(
    number="H-9000", grade="B310", master_sample="W-000", ingots=tuple(ingots)
)
work_bench = AssayBench(bulk)

counter["n"] = 0
try:
    lines = certs.certificate_lines(work_bench, WORK_HEAT)
except Exception:
    bench_mod.AssayBench.run_batch = original
    traceback.print_exc()
    verdict("correctness", "certificate_lines raised on the shipment heat")
observed = counter["n"]
bench_mod.AssayBench.run_batch = original

if len(lines) != WORKLOAD:
    verdict(
        "correctness",
        "expected {0} certificate lines, got {1}".format(WORKLOAD, len(lines)),
    )

print(
    "assay bench runs for the first certificate of {0} ingots: {1} "
    "(threshold {2})".format(WORKLOAD, observed, THRESHOLD)
)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
