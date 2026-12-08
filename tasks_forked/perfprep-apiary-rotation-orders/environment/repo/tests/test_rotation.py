from apiary.rotation import (describe_plan, free_slots, is_retirable,
                             retire_age_for, retirement_list, rotation_note,
                             sort_by_comb_age)
from apiary.models import Frame, Hive, MoveOrder, RotationPlan
from tests.fixtures import sample_hive


def test_retire_age_falls_back():
    assert retire_age_for("autumn") == 3
    assert retire_age_for("mud season") == 4


def test_retirement_list_is_oldest_first():
    tags = [frame.tag for frame in retirement_list(sample_hive())]
    assert tags == ["BX-0007", "BX-0002"]


def test_is_retirable_follows_season():
    frame = Frame("BX-0002", 1, comb_age=4)
    assert is_retirable(frame, "autumn") is True
    assert is_retirable(frame, "winter") is False


def test_rotation_note_reads_a_single_frame():
    hive = sample_hive()
    assert rotation_note(hive, "bx 0002") == "BX-0002: slot 1, season 5"
    assert rotation_note(hive, "BX-4242") == "BX-4242: not mounted"


def test_free_slots_reports_gaps():
    hive = Hive("OUT-9", [Frame("BX-0001", 0), Frame("BX-0004", 3)])
    assert free_slots(hive, upto=5) == [1, 2, 4]


def test_sort_by_comb_age_breaks_ties_on_slot():
    frames = [Frame("A", 2, comb_age=3), Frame("B", 1, comb_age=3),
              Frame("C", 0, comb_age=9)]
    assert [f.tag for f in sort_by_comb_age(frames)] == ["C", "B", "A"]


def test_describe_plan_summarises():
    plan = RotationPlan(orders=[MoveOrder("A", "move", 1, 0, 2, "routine")],
                        moved=1, untouched=0)
    assert describe_plan(plan) == "1 moves, 0 left alone, 1 lines"
