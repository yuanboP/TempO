"""Grading script for the revaluation-notices feature."""
import sys

sys.path.insert(0, ".")

THRESHOLD = 4

try:
    from cadastre import notices as notices_module
    from cadastre.bands import BandIndex
    from cadastre.fixtures import sample_roll
    import cadastre.bands as bands_module
except Exception as exc:
    print("import failed: {0!r}".format(exc))
    print("FAIL(correctness)")
    raise SystemExit(1)


def expected_notices(roll):
    index = BandIndex.build(roll.parcels, roll.zones)
    sizes = {label: len(members) for label, members in index.groups().items()}
    out = []
    for parcel in roll.parcels:
        label = index.label_of(parcel.pid)
        out.append("{0} | {1} | band {2} | peers {3}".format(parcel.pid, parcel.address, label, sizes[label] - 1))
    return out


# ---- functional gate -------------------------------------------------------
try:
    gate_roll = sample_roll()
    produced = list(notices_module.revaluation_notices(gate_roll))
    wanted = expected_notices(gate_roll)
    assert len(produced) == len(wanted), "expected {0} notices, got {1}".format(len(wanted), len(produced))
    for got, want in zip(produced, wanted):
        assert got == want, "notice mismatch:\n  got  {0!r}\n  want {1!r}".format(got, want)

    small = sample_roll(4)
    small_produced = list(notices_module.revaluation_notices(small))
    assert small_produced == expected_notices(small), "small roll mismatch"
except AssertionError as exc:
    print("correctness: {0}".format(exc))
    print("FAIL(correctness)")
    raise SystemExit(1)
except Exception as exc:
    print("correctness: raised {0!r}".format(exc))
    print("FAIL(correctness)")
    raise SystemExit(1)

# ---- instrumented workload -------------------------------------------------
original_build = bands_module.BandIndex.build
tally = {"n": 0}


def counted_build(*args, **kwargs):
    tally["n"] += 1
    return original_build(*args, **kwargs)


bands_module.BandIndex.build = staticmethod(counted_build)

workload_roll = sample_roll()
try:
    notices_module.revaluation_notices(workload_roll)
finally:
    bands_module.BandIndex.build = original_build

print("BandIndex.build calls on first use: {0}".format(tally["n"]))
print("threshold: <= {0}".format(THRESHOLD))

if tally["n"] <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)
print("FAIL(regressed)")
raise SystemExit(1)
