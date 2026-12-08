from apiary.inspection import absentees, inspect_hive
from apiary.models import ChecklistItem
from tests.fixtures import sample_hive


def test_inspection_keeps_checklist_order():
    checklist = [ChecklistItem("BX-0003"), ChecklistItem("bx0001", "stores"),
                 ChecklistItem("BX-4242")]
    notes = inspect_hive(sample_hive(), checklist)
    assert [note.outcome for note in notes] == ["seen", "seen", "absent"]
    assert notes[1].detail == "400 honey cells"


def test_comb_detail_reports_season():
    notes = inspect_hive(sample_hive(), [ChecklistItem("BX-0007", "comb")])
    assert notes[0].detail == "comb in its 6 season"


def test_absentees_lists_unmatched_tags():
    checklist = [ChecklistItem("BX-0001"), ChecklistItem("BX-4242")]
    assert absentees(sample_hive(), checklist) == ["BX-4242"]
