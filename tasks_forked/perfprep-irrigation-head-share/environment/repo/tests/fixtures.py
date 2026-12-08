"""Districts the tests share."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sluice import model  # noqa: E402


def small():
    channels = {
        "HEAD": model.Channel("HEAD", None, 1000),
        "MAIN-A": model.Channel("MAIN-A", "HEAD", 800),
        "MAIN-B": model.Channel("MAIN-B", "HEAD", 500),
        "LAT-A1": model.Channel("LAT-A1", "MAIN-A", 300),
        "LAT-A2": model.Channel("LAT-A2", "MAIN-A", 900),
        "LAT-B1": model.Channel("LAT-B1", "MAIN-B", 200),
    }
    return model.District("Poplar Ditch", channels)


def orders():
    return [
        model.Order("LAT-A1", 120),
        model.Order("MAIN-B", 400),
        model.Order("LAT-B1", 260),
        model.Order("MAIN-A", 700),
    ]
