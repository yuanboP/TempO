from nocturne.model import parse_queue
from nocturne.reporting import (
    band_coverage,
    instruments_used,
    settle_budget,
    throughput_table,
)

QUEUE = parse_queue(
    """
    obs-1, gemma-4k, V, 300, 150
    obs-2, gemma-4k, R, 240, 180
    obs-3, harrow-2m, I, 600, 140
    obs-4, verne-cass, Q, 120, 150
    """
)


def test_band_coverage_skips_absent_bands():
    assert band_coverage(QUEUE) == {
        "gemma-4k": ["R", "V"],
        "harrow-2m": ["I"],
        "verne-cass": [],
    }


def test_settle_budget_adds_up():
    assert settle_budget(QUEUE) == 12 + 12 + 25 + 40


def test_throughput_table():
    assert throughput_table(QUEUE) == [
        ("obs-1", 195),
        ("obs-2", 287),
        ("obs-3", 280),
        ("obs-4", None),
    ]


def test_instruments_used_keeps_order():
    assert instruments_used(QUEUE) == ["gemma-4k", "harrow-2m", "verne-cass"]
