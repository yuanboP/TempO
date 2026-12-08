import io

PATH = "granary/reports.py"
BLOCK = '\n\n@dataclass(frozen=True)\nclass CertificateRow:\n    sample_id: str\n    profile: str\n    value: float\n    within_tolerance: bool\n\n\n@dataclass(frozen=True)\nclass BlendCertificate:\n    lot_id: str\n    rows: tuple\n    spread: dict\n    rejected: tuple\n\n\ndef blend_certificate(lot, profile_names):\n    """A blend sheet covering one lot across several profiles."""\n    rows = []\n    spread = {}\n    rejected = set()\n    for profile_name in profile_names:\n        profile = resolve(profile_name)\n        values = []\n        with open_bench(profile_name) as bench:\n            for sample in lot.samples:\n                value = bench.read(sample)\n                in_band = within_band(profile, value)\n                rows.append(\n                    CertificateRow(sample.sample_id, profile_name, value, in_band)\n                )\n                values.append(value)\n                if not in_band:\n                    rejected.add(sample.sample_id)\n        spread[profile_name] = round(max(values) - min(values), 4) if values else 0.0\n    return BlendCertificate(lot.lot_id, tuple(rows), spread, tuple(sorted(rejected)))\n\n\ndef certificate_lines(certificate):\n    """Render a blend certificate as plain text lines for intake."""\n    lines = ["blend %s" % certificate.lot_id]\n    for profile_name, spread in certificate.spread.items():\n        rejected = sum(\n            1\n            for row in certificate.rows\n            if row.profile == profile_name and not row.within_tolerance\n        )\n        lines.append(\n            "  %-9s spread=%s rejected=%d" % (profile_name, spread, rejected)\n        )\n    return lines\n'
EXTRA_IMPORT = 'from .bench import open_bench'

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if EXTRA_IMPORT and EXTRA_IMPORT not in source:
    marker = "from .bench import read_sample, resolve\n"
    source = source.replace(marker, marker + EXTRA_IMPORT + "\n", 1)

source = source.rstrip("\n") + "\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied blend_certificate to " + PATH)
