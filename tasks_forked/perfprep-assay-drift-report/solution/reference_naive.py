import io

PATH = "assay/reports.py"
src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .probe import window_label",
    "from .probe import read_absorbance, window_label",
)

addition = """

def drift_report(batch, tolerance=0.05, bank=None):
    \"\"\"One row per specimen: reading, nominal value, and the gap between them.\"\"\"
    rows = []
    for specimen in batch.specimens:
        observed = read_absorbance(specimen, bank)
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
print("naive reference applied")
