from loomworks.draft import Draft, DraftError
from loomworks import patterns

import pytest


def test_sizes():
    draft = patterns.twill_2_2(ends=24, picks=12)
    assert draft.ends == 24
    assert draft.picks == 12
    assert draft.shafts == 4


def test_repeat_extends_treadling():
    draft = patterns.plain_weave(ends=8, picks=4).repeat(3)
    assert draft.picks == 12
    assert draft.ends == 8


def test_fingerprint_is_hashable_and_stable():
    a = patterns.point_twill()
    b = patterns.point_twill()
    assert a.fingerprint() == b.fingerprint()
    assert len({a.fingerprint(), b.fingerprint()}) == 1


def test_bad_threading_rejected():
    with pytest.raises(DraftError):
        Draft("bad", 2, [0, 5], [(0,)], [0])


def test_bad_treadling_rejected():
    with pytest.raises(DraftError):
        Draft("bad", 2, [0, 1], [(0,)], [0, 3])


def test_empty_tieup_row_rejected():
    with pytest.raises(DraftError):
        Draft("bad", 2, [0, 1], [()], [0])
