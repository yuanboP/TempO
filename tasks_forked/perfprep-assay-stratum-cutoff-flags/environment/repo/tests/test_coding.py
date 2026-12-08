from coreflow import factorise
from tests.fixtures import chart


def test_codes_keep_caller_row_order():
    depths = [30.0, 5.0, 62.0, 27.5, 130.0, 13.0]
    coding = factorise(chart(), depths)
    assert [coding.label_at(row) for row in range(len(depths))] == [
        "oxide",
        "overburden",
        "sulphide",
        "oxide",
        "basement",
        "saprolite",
    ]


def test_labels_are_in_first_seen_depth_order():
    coding = factorise(chart(), [30.0, 5.0, 62.0, 27.5, 130.0, 13.0])
    assert coding.labels == (
        "overburden",
        "saprolite",
        "oxide",
        "sulphide",
        "basement",
    )


def test_rows_by_label_groups_every_row():
    coding = factorise(chart(), [30.0, 5.0, 62.0, 27.5, 130.0, 13.0])
    buckets = coding.rows_by_label()
    assert buckets["oxide"] == [0, 3]
    assert sum(len(rows) for rows in buckets.values()) == len(coding)


def test_empty_input():
    coding = factorise(chart(), [])
    assert coding.labels == ()
    assert coding.codes == ()
