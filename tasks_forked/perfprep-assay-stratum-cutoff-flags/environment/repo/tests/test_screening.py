from coreflow import screening
from tests.fixtures import small_set


def test_strata_present():
    assert screening.strata_present(small_set()) == [
        "overburden",
        "saprolite",
        "oxide",
        "sulphide",
        "basement",
    ]


def test_mean_grade_by_stratum():
    means = screening.mean_grade_by_stratum(small_set())
    assert round(means["oxide"], 6) == round((0.4 + 0.9) / 2, 6)
    assert round(means["basement"], 6) == 0.1


def test_sample_count_by_stratum():
    counts = screening.sample_count_by_stratum(small_set())
    assert counts["oxide"] == 2
    assert counts["saprolite"] == 1


def test_findings_for_recovery():
    findings = screening.findings_for_recovery(small_set(), 0.85)
    assert [f.sample_id for f in findings] == ["S3", "S6"]
    assert [f.stratum for f in findings] == ["sulphide", "saprolite"]
    assert round(findings[0].shortfall, 6) == round(0.85 - 0.72, 6)


def test_deepest_sample_by_stratum():
    deepest = screening.deepest_sample_by_stratum(small_set())
    assert deepest["oxide"] == "S1"
    assert deepest["basement"] == "S5"
