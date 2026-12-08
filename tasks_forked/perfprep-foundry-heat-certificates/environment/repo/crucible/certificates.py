"""Mill certificates issued for a finished heat."""

from dataclasses import dataclass

from .specs import deviations, within_spec, worst_deviation

IN_SPEC = "in-spec"
OUT_OF_SPEC = "out-of-spec"


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    position: int
    deviations: dict
    verdict: str


@dataclass(frozen=True)
class Certificate:
    heat_id: str
    grade: str
    rows: tuple

    @property
    def accepted(self):
        return all(row.verdict == IN_SPEC for row in self.rows)

    def failing_rows(self):
        return tuple(row for row in self.rows if row.verdict == OUT_OF_SPEC)


def verdict_for(devs):
    return IN_SPEC if within_spec(devs) else OUT_OF_SPEC


def row_for(sample, channels, spec):
    devs = deviations(channels, spec)
    return CertificateRow(sample.sample_id, sample.position, devs, verdict_for(devs))


def render(certificate):
    lines = ["CERT %s grade=%s" % (certificate.heat_id, certificate.grade)]
    for row in certificate.rows:
        lines.append(
            "  %s pos=%d %s worst=%.4f"
            % (row.sample_id, row.position, row.verdict, worst_deviation(row.deviations))
        )
    lines.append("ACCEPTED" if certificate.accepted else "REJECTED")
    return "\n".join(lines)
