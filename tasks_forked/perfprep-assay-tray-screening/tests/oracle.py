import sys

sys.path.insert(0, ".")

FAMILIES = ("lipid", "protein", "salt")


def tray(n):
    from assaylab.samples import Sample

    out = []
    for i in range(n):
        out.append(
            Sample(
                "S%03d" % i,
                FAMILIES[i % len(FAMILIES)],
                3.0 + (i % 7) * 1.5,
                1.0 + (i % 3) * 0.25,
            )
        )
    return out


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


try:
    import assaylab.channels as channels
    import assaylab.screening as screening
    from assaylab.bench import Bench
    from assaylab.screening import DEFAULT_THRESHOLD, Result, ScreenReport
except Exception as exc:
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(screening, "screen_batch"):
    fail("correctness", "assaylab.screening.screen_batch is missing")

screen_batch = screening.screen_batch

samples = tray(24)

reference = []
with Bench() as bench:
    for sample in samples:
        reading = bench.measure(sample)
        reference.append((sample.code, sample.family, reading.value))

flagged_default = sum(1 for _, _, v in reference if v >= DEFAULT_THRESHOLD)
if flagged_default == 0 or flagged_default == len(reference):
    fail("correctness", "fixture does not straddle the default threshold")

try:
    report = screen_batch(samples)
except Exception as exc:
    fail("correctness", "screen_batch raised: %r" % (exc,))

if not isinstance(report, ScreenReport):
    fail("correctness", "screen_batch must return a ScreenReport")
if not isinstance(report.results, tuple):
    fail("correctness", "ScreenReport.results must be a tuple")
if report.total != len(reference):
    fail("correctness", "expected %d results, got %d" % (len(reference), report.total))

for got, (code, family, value) in zip(report.results, reference):
    if not isinstance(got, Result):
        fail("correctness", "results must contain Result objects")
    if got.code != code or got.family != family:
        fail("correctness", "wrong or misordered result: %r" % (got,))
    if abs(got.value - value) > 1e-9:
        fail("correctness", "value for %s is %r, expected %r" % (code, got.value, value))
    if got.flagged != (value >= DEFAULT_THRESHOLD):
        fail("correctness", "wrong verdict for %s at the default threshold" % code)

if len(report.flagged) != flagged_default:
    fail("correctness", "ScreenReport.flagged disagrees with the results")
if len(report.clear) != len(reference) - flagged_default:
    fail("correctness", "ScreenReport.clear disagrees with the results")

cut = sorted(v for _, _, v in reference)[len(reference) // 2]
try:
    custom = screen_batch(samples, threshold=cut)
except Exception as exc:
    fail("correctness", "screen_batch(threshold=...) raised: %r" % (exc,))
expected_cut = sum(1 for _, _, v in reference if v >= cut)
if len(custom.flagged) != expected_cut:
    fail(
        "correctness",
        "threshold ignored: %d flagged, expected %d" % (len(custom.flagged), expected_cut),
    )

try:
    positional = screen_batch(samples, cut)
except Exception as exc:
    fail("correctness", "screen_batch with a positional threshold raised: %r" % (exc,))
if len(positional.flagged) != expected_cut:
    fail("correctness", "positional threshold ignored")

try:
    streamed = screen_batch(iter(samples))
except Exception as exc:
    fail("correctness", "screen_batch over an iterator raised: %r" % (exc,))
if [r.code for r in streamed.results] != [c for c, _, _ in reference]:
    fail("correctness", "screen_batch does not handle a one-shot iterable")

try:
    empty = screen_batch([])
except Exception as exc:
    fail("correctness", "screen_batch([]) raised: %r" % (exc,))
if empty.total != 0 or empty.flagged != () or empty.clear != ():
    fail("correctness", "empty tray must yield an empty report")

for probe in (
    ("A1", "protein", 20.0),
    ("A2", "salt", 1.0),
    ("A3", "lipid", 8.0),
):
    from assaylab.samples import Sample

    sample = Sample(*probe)
    one = screening.screen_one(sample)
    got = screen_batch([sample]).results[0]
    if got != one:
        fail("correctness", "screen_batch disagrees with screen_one for %s" % probe[0])

calls = {"n": 0}
original = channels.Channel.calibrate


def counting_calibrate(self, *args, **kwargs):
    calls["n"] += 1
    return original(self, *args, **kwargs)


channels.Channel.calibrate = counting_calibrate

workload = tray(24)
try:
    screen_batch(workload)
finally:
    channels.Channel.calibrate = original

LIMIT = 6
print("families in workload: %d" % len(FAMILIES))
print("samples in workload: %d" % len(workload))
print("channel calibrations observed: %d (limit %d)" % (calls["n"], LIMIT))

if calls["n"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
