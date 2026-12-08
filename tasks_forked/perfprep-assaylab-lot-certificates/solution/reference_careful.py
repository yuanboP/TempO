#!/usr/bin/env python3
"""Apply the careful reference implementation of certify_lot."""

import io
import os

CERTIFICATES = """\
\"\"\"Certificate rows, flags and the roll-up that goes on the cover sheet.\"\"\"

from dataclasses import dataclass

from .bench import Bench


@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    method: str
    value: float
    flag: str


@dataclass(frozen=True)
class LotCertificate:
    rows: tuple
    summary: dict
    passed: bool


def classify(value, limits):
    \"\"\"Return \"low\", \"high\" or \"in\" for `value` against `limits`.\"\"\"
    if value < limits.low:
        return "low"
    if value > limits.high:
        return "high"
    return "in"


def build_row(sample, reading, config):
    \"\"\"Turn one reading into the row that appears on a certificate.\"\"\"
    value = round(reading.value, 4)
    return CertificateRow(
        sample_id=sample.sample_id,
        method=sample.method,
        value=value,
        flag=classify(value, config.limits_for(sample.method)),
    )


def summarize(rows):
    \"\"\"Roll certificate rows up per method.\"\"\"
    summary = {}
    for row in rows:
        bucket = summary.setdefault(row.method, {"count": 0, "flagged": 0})
        bucket["count"] += 1
        if row.flag != "in":
            bucket["flagged"] += 1
    return summary


def certify_lot(config, samples):
    \"\"\"Certify a whole lot of samples under `config`.\"\"\"
    bench = Bench(config)
    rows = []
    for sample in samples:
        reading = bench.run(sample)
        rows.append(build_row(sample, reading, config))
    rows.sort(key=lambda row: (row.method, row.sample_id))
    ordered = tuple(rows)
    return LotCertificate(
        rows=ordered,
        summary=summarize(ordered),
        passed=all(row.flag == "in" for row in ordered),
    )
"""


def main():
    with io.open(os.path.join("assaylab", "certificates.py"), "w") as handle:
        handle.write(CERTIFICATES)
    path = os.path.join("assaylab", "__init__.py")
    with io.open(path) as handle:
        text = handle.read()
    text = text.replace(
        "from .certificates import CertificateRow, LotCertificate, build_row, classify, summarize",
        "from .certificates import (\n"
        "    CertificateRow,\n"
        "    LotCertificate,\n"
        "    build_row,\n"
        "    certify_lot,\n"
        "    classify,\n"
        "    summarize,\n"
        ")",
    )
    text = text.replace('    "build_row",', '    "build_row",\n    "certify_lot",')
    with io.open(path, "w") as handle:
        handle.write(text)


if __name__ == "__main__":
    main()
