from coreflow import query, report
from tests.fixtures import small_set


def test_program_summary_covers_every_stratum():
    summary = report.program_summary(small_set())
    assert summary["holes"] == ["DDH001", "DDH002"]
    assert [row["stratum"] for row in summary["strata"]] == [
        "overburden",
        "saprolite",
        "oxide",
        "sulphide",
        "basement",
    ]
    assert [f.sample_id for f in summary["recovery_findings"]] == ["S3", "S6"]


def test_render_mentions_each_stratum():
    text = report.render(report.program_summary(small_set()))
    assert "overburden" in text
    assert "short recovery: S3" in text


def test_query_helpers():
    ss = small_set()
    assert query.stratum_of_depth(ss, 45.0) == "transition"
    assert query.describe_depth(ss, 27.5).startswith("oxide (mean grade")
    assert [s.sample_id for s in query.samples_in_stratum(ss, "oxide")] == ["S1", "S4"]
