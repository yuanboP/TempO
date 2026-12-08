from apiary.matching import find_frame, frame_lookup, normalise_tag, tags_of
from tests.fixtures import sample_hive


def test_normalise_drops_separators_and_case():
    assert normalise_tag("BX-0001") == "bx0001"
    assert normalise_tag("bx 0001") == "bx0001"
    assert normalise_tag(None) == ""


def test_lookup_answers_to_full_tag_and_bare_serial():
    table = frame_lookup(sample_hive())
    assert table["bx0002"].position == 1
    assert table["2"].position == 1


def test_find_frame_tolerates_clipboard_spelling():
    hive = sample_hive()
    assert find_frame(hive, "bx 0003").position == 2
    assert find_frame(hive, "BX/0007").comb_age == 5
    assert find_frame(hive, "BX-9999") is None


def test_tags_of_is_slot_order():
    assert tags_of(sample_hive()) == ["BX-0001", "BX-0002", "BX-0003", "BX-0007"]
