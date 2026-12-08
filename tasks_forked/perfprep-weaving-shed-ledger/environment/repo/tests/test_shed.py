from loomworks import shed
from loomworks import patterns


def test_plain_weave_alternates():
    draft = patterns.plain_weave(ends=6, picks=4)
    table = shed.build_table(draft)
    assert table.row(0) == (1, 0, 1, 0, 1, 0)
    assert table.row(1) == (0, 1, 0, 1, 0, 1)


def test_column_reads_down_the_cloth():
    draft = patterns.plain_weave(ends=4, picks=4)
    table = shed.build_table(draft)
    assert table.column(0) == (1, 0, 1, 0)


def test_raised_count():
    draft = patterns.twill_2_2(ends=8, picks=4)
    table = shed.build_table(draft)
    assert table.raised_count(0) == 4


def test_table_for_returns_the_same_table():
    shed.clear_tables()
    draft = patterns.point_twill()
    first = shed.table_for(draft)
    second = shed.table_for(draft)
    assert first is second


def test_table_matches_a_hand_computation():
    draft = patterns.twill_2_2(ends=8, picks=8)
    table = shed.build_table(draft)
    for pick, treadle in enumerate(draft.treadling):
        lifted = set(draft.tieup[treadle])
        wanted = tuple(1 if s in lifted else 0 for s in draft.threading)
        assert table.row(pick) == wanted
