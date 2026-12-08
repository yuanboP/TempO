"""Shared scaffolding for the kilnhouse tests."""

import json
import os
import shutil
import tempfile

GLAZES = [
    {"code": "ash-01", "peak_cone": 10, "hold_minutes": 20,
     "ramp_c_per_hour": 90, "atmosphere": "reduction"},
    {"code": "celadon-04", "peak_cone": 10, "hold_minutes": 15,
     "ramp_c_per_hour": 110, "atmosphere": "reduction"},
    {"code": "shino-02", "peak_cone": 10, "hold_minutes": 30,
     "ramp_c_per_hour": 80, "atmosphere": "oxidation"},
    {"code": "tenmoku-07", "peak_cone": 6, "hold_minutes": 12,
     "ramp_c_per_hour": 150, "atmosphere": "oxidation"},
    {"code": "matte-white", "peak_cone": 6, "hold_minutes": 25,
     "ramp_c_per_hour": 130, "atmosphere": "oxidation"},
]


def make_studio_folder(revision="2024-a", glazes=None, kilns=("bailey", "skutt")):
    root = tempfile.mkdtemp(prefix="kilnhouse-")
    payload = {
        "revision": revision,
        "profiles": list(glazes if glazes is not None else GLAZES),
        "aliases": {"house-white": "matte-white"},
    }
    with open(os.path.join(root, "profiles.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
    with open(os.path.join(root, "kilns.json"), "w", encoding="utf-8") as handle:
        json.dump(list(kilns), handle)
    return root


def drop_studio_folder(root):
    shutil.rmtree(root, ignore_errors=True)
