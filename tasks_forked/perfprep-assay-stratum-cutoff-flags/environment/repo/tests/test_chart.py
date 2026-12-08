import pytest

from coreflow import StratumChart
from tests.fixtures import BOUNDARIES, LABELS, chart


def test_resolve_picks_the_covering_interval():
    c = chart()
    assert c.resolve(0.0) == "overburden"
    assert c.resolve(11.999) == "overburden"
    assert c.resolve(12.0) == "saprolite"
    assert c.resolve(119.9) == "footwall"
    assert c.resolve(400.0) == "basement"


def test_resolve_rejects_depths_above_the_chart():
    with pytest.raises(ValueError):
        chart().resolve(-1.0)


def test_sweep_matches_resolve_over_an_ascending_run():
    c = chart()
    depths = [0.0, 3.0, 12.0, 24.9, 25.0, 57.0, 95.0, 240.0]
    assert c.sweep(depths) == [c.resolve(d) for d in depths]


def test_sweep_rejects_depths_above_the_chart():
    with pytest.raises(ValueError):
        chart().sweep([-0.5, 4.0])


def test_chart_shape_is_validated():
    with pytest.raises(ValueError):
        StratumChart(BOUNDARIES[:3], LABELS)
    with pytest.raises(ValueError):
        StratumChart([5.0, 1.0], ["a", "b"])
    assert len(chart()) == len(LABELS)
