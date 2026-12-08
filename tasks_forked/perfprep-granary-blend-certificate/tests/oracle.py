"""Oracle for granary blend-certificate.

Run from the repository root:  python3 oracle.py
"""

import sys
import traceback

sys.path.insert(0, ".")

PROFILE_NAMES = ["moisture", "protein", "ash"]
LOT_SIZE = 24


def fail(kind, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    import granary.instruments as instruments
    import granary.reports as reports
    from granary.bench import UnknownProfile, read_sample
    from granary.panels import panel_summary
    from granary.profiles import PROFILES, within_band
    from granary.samples import Lot, synthetic_lot
except Exception:
    fail("correctness", "package does not import: " + traceback.format_exc())

lot = synthetic_lot("BLEND-9", LOT_SIZE)

# ---- expectations, built from the package's pre-existing public API --------
expected_rows = []
expected_spread = {}
expected_rejected = set()
expected_bad_per_profile = {}
for name in PROFILE_NAMES:
    profile = PROFILES[name]
    values = []
    bad = 0
    for sample in lot.samples:
        value = read_sample(name, sample)
        ok = within_band(profile, value)
        expected_rows.append((sample.sample_id, name, round(float(value), 4), bool(ok)))
        values.append(value)
        if not ok:
            bad += 1
            expected_rejected.add(sample.sample_id)
    expected_spread[name] = round(max(values) - min(values), 4)
    expected_bad_per_profile[name] = bad

if len({row[3] for row in expected_rows}) < 2:
    fail("correctness", "fixture degenerate: every row has the same band verdict")

# ---- sanity: the package's own surface still works -------------------------
try:
    if panel_summary(lot, "moisture").count != LOT_SIZE:
        fail("correctness", "panel_summary no longer summarises the whole lot")
except SystemExit:
    raise
except Exception:
    fail("correctness", "panel_summary broke: " + traceback.format_exc())

certify = getattr(reports, "blend_certificate", None)
if certify is None:
    fail("correctness", "granary.reports.blend_certificate is missing")

# ---- instrument from outside the package, then run the workload ONCE -------
calibrations = {"n": 0}
original_calibrate = instruments.Bench.calibrate


def counting_calibrate(self, *args, **kwargs):
    calibrations["n"] += 1
    return original_calibrate(self, *args, **kwargs)


instruments.Bench.calibrate = counting_calibrate
error = None
certificate = None
try:
    certificate = certify(lot, PROFILE_NAMES)
except Exception:
    error = traceback.format_exc()
finally:
    instruments.Bench.calibrate = original_calibrate

observed = calibrations["n"]

# ---- functional gate FIRST -------------------------------------------------
if error is not None:
    fail("correctness", "blend_certificate raised: " + error)

try:
    if getattr(certificate, "lot_id", None) != lot.lot_id:
        fail("correctness", "lot_id mismatch: %r" % (getattr(certificate, "lot_id", None),))

    rows = [
        (r.sample_id, r.profile, round(float(r.value), 4), bool(r.within_tolerance))
        for r in certificate.rows
    ]
    if rows != expected_rows:
        for got, want in zip(rows, expected_rows):
            if got != want:
                fail("correctness", "row mismatch: got %r want %r" % (got, want))
        fail(
            "correctness",
            "rows length mismatch: got %d want %d" % (len(rows), len(expected_rows)),
        )

    spread = dict(certificate.spread)
    if {k: round(float(v), 4) for k, v in spread.items()} != expected_spread:
        fail("correctness", "spread mismatch: got %r want %r" % (spread, expected_spread))
    if list(spread) != PROFILE_NAMES:
        fail("correctness", "spread key order: got %r want %r" % (list(spread), PROFILE_NAMES))

    rejected = tuple(certificate.rejected)
    if rejected != tuple(sorted(expected_rejected)):
        fail(
            "correctness",
            "rejected mismatch: got %r want %r"
            % (rejected, tuple(sorted(expected_rejected))),
        )

    empty = certify(Lot("EMPTY", ()), PROFILE_NAMES)
    if tuple(empty.rows) != ():
        fail("correctness", "empty lot should have no rows")
    if {k: round(float(v), 4) for k, v in dict(empty.spread).items()} != {
        n: 0.0 for n in PROFILE_NAMES
    }:
        fail("correctness", "empty lot spread should be 0.0 per profile")
    if tuple(empty.rejected) != ():
        fail("correctness", "empty lot should reject nothing")

    try:
        certify(lot, ["moisture", "starch"])
    except UnknownProfile:
        pass
    except Exception as exc:
        fail("correctness", "unknown profile raised %r, expected UnknownProfile" % (exc,))
    else:
        fail("correctness", "unknown profile did not raise UnknownProfile")

    try:
        certify(Lot("EMPTY", ()), ["starch"])
    except UnknownProfile:
        pass
    except Exception as exc:
        fail(
            "correctness",
            "unknown profile on empty lot raised %r, expected UnknownProfile" % (exc,),
        )
    else:
        fail("correctness", "unknown profile on empty lot did not raise UnknownProfile")

    render = getattr(reports, "certificate_lines", None)
    if render is None:
        fail("correctness", "granary.reports.certificate_lines is missing")
    lines = render(certificate)
    want_lines = ["blend %s" % lot.lot_id] + [
        "  %-9s spread=%s rejected=%d"
        % (name, expected_spread[name], expected_bad_per_profile[name])
        for name in PROFILE_NAMES
    ]
    if list(lines) != want_lines:
        fail("correctness", "certificate_lines mismatch: got %r want %r" % (list(lines), want_lines))
except SystemExit:
    raise
except Exception:
    fail("correctness", "certificate malformed: " + traceback.format_exc())

# ---- efficiency ------------------------------------------------------------
threshold = 3 * len(PROFILE_NAMES)
print("bench trim sweeps observed: %d" % observed)
print("threshold: <= %d (for %d profiles over %d samples)" % (threshold, len(PROFILE_NAMES), LOT_SIZE))

if observed <= threshold:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
