"""Grade a submission for the intake-manifest-audit task."""

import subprocess
import sys

THRESHOLD = 8


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def build_rows():
    grades = ["OX-14", "SUL-3", "CAR-9", "MIX-2"]
    profiles = {
        "OX-14": ["cu=0.90; as=0.06; fe=24.0", "cu=0.40; s=1.30", "cu=0.05; fe=8.0",
                  "au=1.60; cu=0.36"],
        "SUL-3": ["s=9.10; zn=3.00", "s=4.50; cu=1.20", "pb=1.00; zn=2.60", "s=1.00"],
        "CAR-9": ["c=3.40; au=2.30", "c=1.30; sb=0.50", "as=0.03; fe=16.0", "au=0.50"],
        "MIX-2": ["cu=0.70; zn=1.90", "pb=1.50; s=5.10", "cu=0.10", "zn=2.00; s=5.50"],
    }
    rows = []
    for i in range(64):
        grade = grades[i % len(grades)]
        blob = profiles[grade][(i // len(grades)) % 4]
        rows.append({
            "parcel_id": "P%03d" % i,
            "grade_code": grade,
            "mass_kg": str(400 + 17 * i),
            "assays": blob,
        })
    return rows


def main():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        fail("correctness", "existing test suite does not pass:\n" + proc.stdout + proc.stderr)

    try:
        from assay import rulebook
        from assay import screening
        from assay.intake import manifest_from_rows
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "package does not import: %r" % (exc,))

    if not hasattr(screening, "audit_manifest"):
        fail("correctness", "assay.screening.audit_manifest is missing")

    calls = {"n": 0}
    original = rulebook.compile_rulebook

    def counted(*args, **kwargs):
        calls["n"] += 1
        return original(*args, **kwargs)

    rulebook.compile_rulebook = counted

    manifest = manifest_from_rows("MN-9042", "Kestrel Haulage", build_rows())

    try:
        report = screening.audit_manifest(manifest)
    except Exception as exc:  # noqa: BLE001
        rulebook.compile_rulebook = original
        fail("correctness", "audit_manifest raised: %r" % (exc,))
    observed = calls["n"]
    rulebook.compile_rulebook = original

    # ---- functional gate -------------------------------------------------
    expected_entries = [screening.screen_one(p) for p in manifest.parcels]
    counts = {}
    for verdict in expected_entries:
        for code in verdict.flags:
            counts[code] = counts.get(code, 0) + 1
    expected = {
        "reference": "MN-9042",
        "entries": expected_entries,
        "holds": sum(1 for v in expected_entries if v.status == "hold"),
        "cleared": sum(1 for v in expected_entries if v.status == "clear"),
        "top_flag": (sorted(counts, key=lambda c: (-counts[c], c))[0] if counts else None),
    }

    if not isinstance(report, dict):
        fail("correctness", "audit_manifest returned %r, expected a dict" % (type(report),))
    missing = [k for k in expected if k not in report]
    if missing:
        fail("correctness", "report is missing keys: %s" % (", ".join(sorted(missing)),))
    for key in ("reference", "holds", "cleared", "top_flag"):
        if report[key] != expected[key]:
            fail("correctness", "report[%r] == %r, expected %r" % (key, report[key], expected[key]))
    if list(report["entries"]) != expected_entries:
        fail("correctness", "report['entries'] does not match a parcel-by-parcel screening")

    empty = manifest_from_rows("MN-9043", "None", [])
    try:
        blank = screening.audit_manifest(empty)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "audit_manifest raised on an empty manifest: %r" % (exc,))
    if list(blank["entries"]) or blank["holds"] or blank["cleared"] or blank["top_flag"] is not None:
        fail("correctness", "empty manifest should audit to an empty report, got %r" % (blank,))

    # ---- efficiency gate -------------------------------------------------
    print("rulebook compilations on first audit: %d (threshold: <= %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
