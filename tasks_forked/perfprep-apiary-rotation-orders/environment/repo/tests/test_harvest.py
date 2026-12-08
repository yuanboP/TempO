from apiary.harvest import harvest_manifest, total_stores
from tests.fixtures import sample_hive


def test_manifest_rows_follow_request_order():
    rows = harvest_manifest(sample_hive(), ["BX-0002", "BX-4242", "bx 0007"])
    assert [row.tag for row in rows] == ["BX-0002", "BX-4242", "BX-0007"]
    assert [row.drawn for row in rows] == [True, False, True]


def test_missing_tag_rows_are_empty():
    rows = harvest_manifest(sample_hive(), ["nope"])
    assert rows[0].honey_cells == 0 and rows[0].drawn is False


def test_total_stores_skips_unknown_tags():
    assert total_stores(sample_hive(), ["BX-0001", "BX-0003", "nope"]) == 520
