from loomworks import patterns, query


def test_shed_of_matches_the_pick():
    draft = patterns.twill_2_2(ends=8, picks=8)
    lifted = set(draft.tieup[draft.treadling[5]])
    wanted = tuple(1 if s in lifted else 0 for s in draft.threading)
    assert query.shed_of(draft, 5) == wanted


def test_ends_on_shaft():
    draft = patterns.plain_weave(ends=6, picks=2)
    assert query.ends_on_shaft(draft, 0) == (0, 2, 4)


def test_shafts_of_treadle():
    draft = patterns.twill_2_2()
    assert query.shafts_of_treadle(draft, 1) == (1, 2)
