"""Grading script for the bobbin-ledger feature. Run from the repo root."""

import subprocess
import sys

WIDTH = 48
THRESHOLD = 3 * WIDTH


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(0 if kind == "regressed" else 1)


def rows(width):
    fibres = ["linen", "wool", "silk", "cotton"]
    return [
        (slot, fibres[slot % len(fibres)], 8 + (slot % 7), "D-%03d" % (slot % 11))
        for slot in range(width)
    ]


def main():
    existing = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if existing.returncode != 0:
        fail("correctness", "existing tests fail:\n" + existing.stdout + existing.stderr)

    try:
        from loomworks import build_warp, models, shade
        from loomworks.session import MillSession
        from loomworks import dressing
    except Exception as exc:  # pragma: no cover
        fail("correctness", "package will not import: %r" % (exc,))

    ledger = getattr(dressing, "bobbin_ledger", None)
    if ledger is None:
        fail("correctness", "loomworks.dressing.bobbin_ledger is missing")

    # --- functional gate -------------------------------------------------
    small = rows(9)
    session = MillSession()
    warp = session.admit(build_warp("check", 3, list(reversed(small))))
    key = shade.shade_key(warp)
    want = [
        {
            "bobbin": "B%04d" % (slot + 1),
            "tag": "%s/%03d" % (key[:10], slot),
            "fibre": row[1],
            "twist": row[2],
            "dye_lot": row[3],
        }
        for slot, row in enumerate(small)
    ]
    try:
        got = ledger(session, warp)
    except Exception as exc:
        fail("correctness", "bobbin_ledger raised: %r" % (exc,))
    if not isinstance(got, list) or len(got) != len(want):
        fail("correctness", "expected %d ledger lines, got %r" % (len(want), got))
    for index, (a, b) in enumerate(zip(want, got)):
        if not isinstance(b, dict):
            fail("correctness", "line %d is not a mapping: %r" % (index, b))
        for field in a:
            if b.get(field) != a[field]:
                fail(
                    "correctness",
                    "line %d field %r: expected %r, got %r"
                    % (index, field, a[field], b.get(field)),
                )

    empty = MillSession().admit(build_warp("bare", 2, []))
    try:
        if ledger(MillSession(), empty) != []:
            fail("correctness", "an empty warp must give an empty ledger")
    except Exception as exc:
        fail("correctness", "bobbin_ledger raised on an empty warp: %r" % (exc,))

    # a second warp must not inherit the first warp's tags
    other = MillSession()
    warp_b = other.admit(build_warp("other", 3, rows(6)))
    tag_b = ledger(other, warp_b)[0]["tag"]
    if tag_b[:10] != shade.shade_key(warp_b)[:10]:
        fail("correctness", "tag does not carry this warp's shade key: %r" % tag_b)

    # --- measurement -----------------------------------------------------
    seen = {"n": 0}
    real = models.Strand.blend_bytes

    def counted(self):
        seen["n"] += 1
        return real(self)

    models.Strand.blend_bytes = counted

    load = MillSession()
    big = load.admit(build_warp("winding-run", 4, rows(WIDTH)))
    ledger(load, big)
    models.Strand.blend_bytes = real

    print("strand readings on first ledger: %d (threshold %d, %d ends)"
          % (seen["n"], THRESHOLD, WIDTH))
    if seen["n"] > THRESHOLD:
        print("FAIL(regressed)")
        sys.exit(0)
    print("PASS(efficient)")


if __name__ == "__main__":
    main()
