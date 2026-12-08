from loomworks import patterns, report


def test_pick_balance_is_zero_for_plain_weave():
    draft = patterns.plain_weave(ends=10, picks=6)
    assert report.pick_balance(draft) == [0] * 6


def test_end_coverage_is_half_for_plain_weave():
    draft = patterns.plain_weave(ends=8, picks=8)
    assert report.end_coverage(draft) == (0.5,) * 8


def test_float_lengths_for_twill():
    draft = patterns.twill_2_2(ends=8, picks=8)
    lengths = report.float_lengths(draft)
    assert len(lengths) == 8
    assert max(lengths) >= 2


def test_summary_fields():
    draft = patterns.point_twill()
    digest = report.summary(draft)
    assert digest["name"] == "point twill"
    assert digest["ends"] == draft.ends
    assert digest["picks"] == draft.picks
    assert digest["widest_float"] >= 1
