"""Grade kilnhouse.report.load_summary. Run from the repo root."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

THRESHOLD = 3
PIECE_COUNT = 40


def fail(kind, message):
    print(message)
    print("FAIL(" + kind + ")")
    sys.exit(1)


def build_folder(glaze_count):
    root = tempfile.mkdtemp(prefix="kilnhouse-oracle-")
    profiles = []
    for index in range(glaze_count):
        profiles.append(
            {
                "code": "g{0:02d}".format(index),
                "peak_cone": 6 if index % 2 else 10,
                "hold_minutes": 10 + index,
                "ramp_c_per_hour": 80 + index,
                "atmosphere": "reduction" if index % 3 else "oxidation",
            }
        )
    payload = {"revision": "oracle", "profiles": profiles, "aliases": {"house": "g00"}}
    with open(os.path.join(root, "profiles.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
    return root


proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", (proc.stdout + proc.stderr)[-3000:])

sys.path.insert(0, os.getcwd())
from kilnhouse import catalog, report  # noqa: E402
from kilnhouse.pieces import Piece  # noqa: E402

if not hasattr(report, "load_summary"):
    fail("correctness", "kilnhouse.report.load_summary is missing")

root = build_folder(6)
try:
    pieces = [
        Piece("bowl-1", "g00", 20),
        Piece("bowl-1", "house", 20),
        Piece("mug-3", "g01", 12),
        Piece("vase-9", "missing-glaze", 30),
        Piece("tile-2", "g05", 8),
    ]
    expected = [
        "bowl-1: cone 10, hold 10m, oxidation",
        "bowl-1: cone 10, hold 10m, oxidation",
        "mug-3: cone 6, hold 11m, reduction",
        "vase-9: unknown glaze missing-glaze",
        "tile-2: cone 6, hold 15m, reduction",
    ]
    try:
        observed = report.load_summary(root, pieces)
    except Exception as error:  # noqa: BLE001
        fail("correctness", "load_summary raised: " + repr(error))
    if list(observed) != expected:
        fail(
            "correctness",
            "expected " + repr(expected) + " got " + repr(observed),
        )
    if report.describe_glaze(root, "g01") != "g01: cone 6, hold 11m, reduction":
        fail("correctness", "describe_glaze changed behaviour")
    if report.describe_ramp(root, "g02") != "g02 ramps at 82 C/h":
        fail("correctness", "describe_ramp changed behaviour")
finally:
    shutil.rmtree(root, ignore_errors=True)

calls = {"n": 0}
original = catalog.read_profile_book


def counted(*args, **kwargs):
    calls["n"] += 1
    return original(*args, **kwargs)


catalog.read_profile_book = counted

work_root = build_folder(12)
try:
    load = [
        Piece("p{0:02d}".format(i), "g{0:02d}".format(i % 12), 10 + (i % 5))
        for i in range(PIECE_COUNT)
    ]
    result = report.load_summary(work_root, load)
finally:
    catalog.read_profile_book = original
    shutil.rmtree(work_root, ignore_errors=True)

if len(result) != PIECE_COUNT:
    fail("correctness", "load_summary returned " + str(len(result)) + " lines")

print("profile book reads: " + str(calls["n"]))
print("threshold: " + str(THRESHOLD))
if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
