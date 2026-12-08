"""Grader for the inhibit-list feature. Run with python3 from the repo root."""

import subprocess
import sys

THRESHOLD = 3


def fail(kind, why):
    print("reason: " + why)
    print("FAIL(" + kind + ")")
    sys.exit(1)


def main():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout).strip().splitlines()[-12:]
        fail("correctness", "existing tests fail: " + " | ".join(tail))

    sys.path.insert(0, ".")
    try:
        from gantry import console, cues, patch
        from gantry import patch as patch_mod
    except Exception as exc:
        fail("correctness", "import failed: %r" % (exc,))

    # ---- functional gate -------------------------------------------------
    def demo_rig():
        rig = patch.Rig()
        rig.add(patch.Fixture("FOH-1", 1, 1))
        rig.add(patch.Fixture("FOH-2", 1, 2))
        rig.add(patch.Fixture("BOOM_3", 1, 10, footprint=4))
        rig.add(patch.Fixture("CYC 4", 2, 1, footprint=3))
        return rig

    book = patch.PatchBook(demo_rig())
    start = [10, 20, 30, 40]

    doc = {
        "id": "12",
        "fade": 4,
        "levels": {"FOH-1": 80, "FOH-2": 80, "BOOM_3": 60, "cyc 4": 45},
        "inhibits": ["FOH-2", "1/11"],
    }
    try:
        cue = cues.parse_cue(doc)
    except Exception as exc:
        fail("correctness", "parse_cue raised on an inhibits document: %r" % (exc,))
    if list(getattr(cue, "inhibits", [])) != ["FOH-2", "1/11"]:
        fail("correctness", "parse_cue did not carry inhibits in document order")
    if cue.fade != 4.0 or cue.ident != "12":
        fail("correctness", "parse_cue mangled the existing cue fields")

    got = cues.apply_cue(book, cue, start)
    if list(got) != [80, 20, 30, 45]:
        fail("correctness", "apply_cue with inhibits gave %r, want [80, 20, 30, 45]" % (got,))
    if list(start) != [10, 20, 30, 40]:
        fail("correctness", "apply_cue mutated the incoming state")

    plain = cues.apply_cue(book, cues.parse_cue({"id": "13", "levels": doc["levels"]}), start)
    if list(plain) != [80, 80, 60, 45]:
        fail("correctness", "a cue without inhibits changed behaviour: %r" % (plain,))

    unknown = cues.apply_cue(
        book,
        cues.parse_cue({"id": "14", "levels": {"FOH-1": 55}, "inhibits": ["ghost", "9/9"]}),
        start,
    )
    if list(unknown) != [55, 20, 30, 40]:
        fail("correctness", "unmatched inhibit tokens were not ignored: %r" % (unknown,))

    stacked = cues.play(
        book,
        [
            {"id": "1", "levels": {"FOH-1": 50, "FOH-2": 50, "cyc-4": 50}},
            {"id": "2", "levels": {"FOH-1": 90, "FOH-2": 90}, "inhibits": ["foh 1"]},
            {"id": "3", "levels": {"FOH-1": 30}},
        ],
    )
    if list(stacked) != [30, 90, 0, 50]:
        fail("correctness", "inhibition leaked across the cue stack: %r" % (stacked,))

    addr_only = cues.apply_cue(
        book,
        cues.parse_cue({"id": "15", "levels": {"BOOM_3": 99}, "inhibits": ["1/13"]}),
        start,
    )
    if list(addr_only) != [10, 20, 30, 40]:
        fail("correctness", "an address inside a footprint did not inhibit: %r" % (addr_only,))

    sheet = console.level_sheet(book, start, ["FOH-1", "nope"])
    if sheet != [("FOH-1", 10)]:
        fail("correctness", "console helpers stopped working: %r" % (sheet,))

    # ---- instrumentation -------------------------------------------------
    calls = {"n": 0}
    original = patch_mod.compile_slots

    def counted(rig):
        calls["n"] += 1
        return original(rig)

    patch_mod.compile_slots = counted
    try:
        big = patch.Rig()
        for i in range(500):
            big.add(patch.Fixture("SPOT-%d" % i, 1 + i // 100, 1 + 5 * (i % 100), footprint=4))

        levels = {}
        for i in range(0, 500, 2):
            levels["spot %d" % i] = 40 + (i % 50)
        tokens = []
        for i in range(1, 300, 2):
            tokens.append("SPOT_%d" % i if i % 4 == 1 else "%d/%d" % (1 + i // 100, 1 + 5 * (i % 100)))

        show_book = patch.PatchBook(big)
        final = cues.play(
            show_book,
            [{"id": "load", "levels": levels, "inhibits": tokens}],
            [7] * len(big),
        )
    finally:
        patch_mod.compile_slots = original

    observed = calls["n"]
    print("compile_slots calls on the first show: %d (threshold %d)" % (observed, THRESHOLD))

    if final[0] != 40 or final[1] != 7:
        fail("correctness", "workload playback produced the wrong state")

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
