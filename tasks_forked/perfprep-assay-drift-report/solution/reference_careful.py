import io, re

PATH = "assay/reports.py"
src = io.open(PATH, encoding="utf-8").read()

addition = """

def drift_report(batch, tolerance=0.05, bank=None):
    \"\"\"One row per specimen: reading, nominal value, and the gap between them.\"\"\"
    bank = bank or DEFAULT_BANK
    rows = []
    with bank.channel() as handle:
        for specimen in batch.specimens:
            observed = handle.absorbance(specimen)
            drift = round(observed - specimen.nominal, 4)
            rows.append(
                {
                    "ident": specimen.ident,
                    "window": window_label(specimen),
                    "observed": observed,
                    "nominal": specimen.nominal,
                    "drift": drift,
                    "flagged": abs(drift) > tolerance,
                }
            )
    return rows
"""

if "def drift_report(" not in src:
    src = src.rstrip("\n") + "\n" + addition
io.open(PATH, "w", encoding="utf-8").write(src)
print("careful reference applied")
