"""Grade a candidate implementation of palette.families.shade_families."""

import sys

sys.path.insert(0, ".")

WORKLOAD = 320
THRESHOLD = 4


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    from palette import spectra
    from palette.catalog import sample_run
    from palette.families import family_label, shade_key
    from palette.match import render_batch
    import palette.families as families
except Exception as exc:  # pragma: no cover
    fail("correctness", "import error: %r" % (exc,))

shade_families = getattr(families, "shade_families", None)
if not callable(shade_families):
    fail("correctness", "palette.families.shade_families is missing")


def expected(swatches, illuminant):
    readings = render_batch(swatches, illuminant)
    grouped = {}
    for swatch in swatches:
        grouped.setdefault(shade_key(readings[swatch.code]), []).append(swatch.code)
    pairs = [(family_label(key), sorted(codes)) for key, codes in grouped.items()]
    pairs.sort(key=lambda pair: pair[0])
    return pairs


def normalise(value):
    try:
        return [(str(label), list(codes)) for label, codes in value]
    except Exception as exc:
        fail("correctness", "result is not a list of (label, codes) pairs: %r" % (exc,))


# ---- functional gate ------------------------------------------------------
for illuminant in ("north-window", "tungsten", "overcast", "candle"):
    for size in (0, 1, 5, 40, 91):
        run = sample_run(size, seed=size + 3)
        want = expected(run, illuminant)
        try:
            got = normalise(shade_families(run, illuminant))
        except Exception as exc:
            fail("correctness", "raised on %s/%d: %r" % (illuminant, size, exc))
        if got != want:
            fail(
                "correctness",
                "wrong grouping for %s/%d\n  expected %r\n  got      %r"
                % (illuminant, size, want[:3], got[:3]),
            )
        codes = sorted(code for _, group in got for code in group)
        if codes != sorted(s.code for s in run):
            fail("correctness", "swatches lost or duplicated on %s/%d" % (illuminant, size))

# ---- measurement ----------------------------------------------------------
calls = {"n": 0}
original = spectra.compile_lightbank


def counted(*args, **kwargs):
    calls["n"] += 1
    return original(*args, **kwargs)


spectra.compile_lightbank = counted

run = sample_run(WORKLOAD, seed=1)
calls["n"] = 0
try:
    result = normalise(shade_families(run, "north-window"))
finally:
    spectra.compile_lightbank = original

observed = calls["n"]

if sorted(code for _, group in result for code in group) != sorted(s.code for s in run):
    fail("correctness", "workload result does not cover the run")

print("workload swatches: %d" % WORKLOAD)
print("compile_lightbank calls: %d (threshold <= %d)" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
