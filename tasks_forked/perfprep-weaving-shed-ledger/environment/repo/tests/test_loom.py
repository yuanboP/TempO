from loomworks import patterns
from loomworks.loom import Loom


def test_shed_at_matches_treadling():
    draft = patterns.twill_2_2(ends=8, picks=8)
    loom = Loom(draft)
    lifted = set(draft.tieup[draft.treadling[3]])
    wanted = tuple(1 if s in lifted else 0 for s in draft.threading)
    assert loom.shed_at(3) == wanted


def test_advance_wraps():
    draft = patterns.plain_weave(ends=4, picks=4)
    loom = Loom(draft)
    for _ in range(4):
        loom.advance()
    assert loom.position == 0


def test_throw_returns_one_row_per_shuttle_pass():
    draft = patterns.plain_weave(ends=4, picks=4)
    loom = Loom(draft)
    thrown = loom.throw(6)
    assert len(thrown) == 6
    assert thrown[0] == thrown[2]


def test_rest_returns_to_the_first_pick():
    draft = patterns.point_twill()
    loom = Loom(draft)
    loom.throw(5)
    loom.rest()
    assert loom.position == 0
