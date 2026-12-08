"""Screening reports over a sample set, grouped by stratum."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    sample_id: str
    stratum: str
    grade: float
    shortfall: float


def strata_present(sample_set):
    """Stratum labels touched by the set, in first-seen depth order."""
    return list(sample_set.coding().labels)


def mean_grade_by_stratum(sample_set):
    totals = {}
    counts = {}
    coding = sample_set.coding()
    for sample, code in zip(sample_set.samples, coding.codes):
        label = coding.labels[code]
        totals[label] = totals.get(label, 0.0) + sample.grade
        counts[label] = counts.get(label, 0) + 1
    return {label: totals[label] / counts[label] for label in totals}


def mean_recovery_by_stratum(sample_set):
    coding = sample_set.coding()
    out = {}
    for label, rows in coding.rows_by_label().items():
        out[label] = sum(sample_set.samples[row].recovery for row in rows) / len(rows)
    return out


def sample_count_by_stratum(sample_set):
    coding = sample_set.coding()
    counts = {label: 0 for label in coding.labels}
    for code in coding.codes:
        counts[coding.labels[code]] += 1
    return counts


def findings_for_recovery(sample_set, floor):
    """One finding per sample logged below the recovery ``floor``."""
    findings = []
    coding = sample_set.coding()
    for sample, code in zip(sample_set.samples, coding.codes):
        if sample.recovery < floor:
            findings.append(
                Finding(
                    sample.sample_id,
                    coding.labels[code],
                    sample.grade,
                    round(floor - sample.recovery, 6),
                )
            )
    return findings


def deepest_sample_by_stratum(sample_set):
    coding = sample_set.coding()
    out = {}
    for label, rows in coding.rows_by_label().items():
        best = max(rows, key=lambda row: sample_set.samples[row].depth)
        out[label] = sample_set.samples[best].sample_id
    return out
