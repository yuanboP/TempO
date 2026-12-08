from apiary.yard import Yard
from tests.fixtures import sample_hive


def test_yard_locates_a_frame_in_a_named_hive():
    yard = Yard([sample_hive()])
    assert yard.locate("OUT-3", "bx0003").position == 2
    assert yard.locate("OUT-4", "bx0003") is None


def test_codes_are_sorted():
    yard = Yard([sample_hive()])
    yard.build("OUT-1")
    assert yard.codes() == ["OUT-1", "OUT-3"]


def test_census_counts_distinct_frames():
    yard = Yard([sample_hive()])
    assert yard.census() == {"OUT-3": 4}
