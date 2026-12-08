"""Grade a shedmill patch for sample_pick correctness and parse reuse."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
WORKLOAD = 24

WORK_SRC = """
TITLE workload-twill
SHAFTS 8
THREADING 8(1 2 3 4 5 6 7 8)
TIEUP 1:1,2 2:2,3 3:3,4 4:4,5 5:5,6 6:6,7 7:7,8 8:1,8
TREADLING 8(1 2 3 4 5 6 7 8)
WARP 16(cream tan navy gold)
"""

CHECK_SRC = """
TITLE office-check
SHAFTS 4
THREADING 4(1 2 3 4)
TIEUP 1:1,2 2:2,3 3:3,4 4:4,1
TREADLING 4(1 2 3 4)
WARP 4(2(cream madder))
"""


def _fail_correctness() -> None:
    print("FAIL(correctness)")


def _existing_tests_pass() -> bool:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def _functional_gate() -> bool:
    if not _existing_tests_pass():
        return False
    try:
        from shedmill.draft import parse_draft
        from shedmill.errors import DraftError
        from shedmill.floor import WeavingFloor
        from shedmill.recipes import HERRINGBONE, TABBY
        from shedmill.swatch import face_row, paint_face, sample_pick
        from shedmill.vault import DraftVault
    except Exception:
        traceback.print_exc()
        return False

    try:
        tabby = parse_draft(TABBY)
        for pick, weft in ((0, "black"), (1, "gold"), (7, "woad"), (16, "navy")):
            got = sample_pick(TABBY, pick, weft)
            expected = face_row(tabby, pick, weft)
            if got != expected:
                return False

        painted = paint_face(parse_draft(HERRINGBONE), ["indigo", "gold", "cream"])
        for row in painted:
            got = sample_pick(HERRINGBONE, row["pick"], row["weft"])
            if got != row:
                return False

        vault = DraftVault()
        held = vault.catalog("office-check", CHECK_SRC)
        for pick in range(held.repeat + 3):
            weft = "navy" if pick % 2 == 0 else "tan"
            got = sample_pick(CHECK_SRC, pick, weft)
            expected = face_row(held, pick, weft)
            if got != expected:
                return False

        floor = WeavingFloor(vault)
        woven = floor.weave("office-check", ["black", "cream", "black", "cream"])
        for row in woven:
            got = sample_pick(CHECK_SRC, row["pick"], row["weft"])
            if got != row:
                return False

        if sample_pick(CHECK_SRC, 0, "woad")["face"][0] not in {"cream", "woad"}:
            return False
        if len(sample_pick(CHECK_SRC, 0, "woad")["face"]) != 16:
            return False

        try:
            sample_pick("SHAFTS 2\nTHREADING 1 2", 0, "navy")
        except DraftError:
            pass
        else:
            return False
    except Exception:
        traceback.print_exc()
        return False
    return True


def _install_probe():
    import shedmill.draft as draft_mod

    real = draft_mod.parse_draft
    box = {"n": 0}

    def probe(source, *args, **kwargs):
        box["n"] += 1
        return real(source, *args, **kwargs)

    draft_mod.parse_draft = probe
    for name, mod in list(sys.modules.items()):
        if not name or not name.startswith("shedmill") or mod is None:
            continue
        for attr in dir(mod):
            try:
                if getattr(mod, attr) is real:
                    setattr(mod, attr, probe)
            except Exception:
                continue
    return box


def _count_workload() -> int:
    box = _install_probe()
    import shedmill.swatch as swatch_mod

    importlib.reload(swatch_mod)
    sample_pick = swatch_mod.sample_pick
    wefts = ("madder", "woad", "gold", "black")
    for index in range(WORKLOAD):
        sample_pick(WORK_SRC, index, wefts[index % 4])
    return box["n"]


def main() -> None:
    if not _functional_gate():
        _fail_correctness()
        return
    observed = _count_workload()
    print(f"observed={observed} threshold={THRESHOLD}")
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
