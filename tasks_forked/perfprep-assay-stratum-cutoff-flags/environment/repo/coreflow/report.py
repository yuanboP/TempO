"""The end-of-program summary sheet."""

from . import screening


def program_summary(sample_set, recovery_floor=0.85):
    grades = screening.mean_grade_by_stratum(sample_set)
    recoveries = screening.mean_recovery_by_stratum(sample_set)
    counts = screening.sample_count_by_stratum(sample_set)
    deepest = screening.deepest_sample_by_stratum(sample_set)

    rows = []
    for label in screening.strata_present(sample_set):
        rows.append(
            {
                "stratum": label,
                "samples": counts[label],
                "mean_grade": round(grades[label], 6),
                "mean_recovery": round(recoveries[label], 6),
                "deepest_sample": deepest[label],
            }
        )
    return {
        "holes": sample_set.holes(),
        "strata": rows,
        "recovery_findings": screening.findings_for_recovery(
            sample_set, recovery_floor
        ),
    }


def render(summary):
    lines = ["holes: " + ", ".join(summary["holes"])]
    for row in summary["strata"]:
        lines.append(
            "%-12s n=%-4d grade=%.3f recovery=%.3f deepest=%s"
            % (
                row["stratum"],
                row["samples"],
                row["mean_grade"],
                row["mean_recovery"],
                row["deepest_sample"],
            )
        )
    for finding in summary["recovery_findings"]:
        lines.append("  short recovery: %s in %s" % (finding.sample_id, finding.stratum))
    return "\n".join(lines)
