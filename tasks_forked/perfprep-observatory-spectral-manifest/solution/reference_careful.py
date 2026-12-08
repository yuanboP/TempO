import os

PATH = os.path.join("observatory", "report.py")

CODE = """
def spectral_manifest(plan, catalog):
    records = catalog.resolve_batch(plan.designations())
    manifest = []
    for exposure in plan.exposures:
        record = records[exposure.designation]
        manifest.append(
            {
                "slot": exposure.slot,
                "label": exposure.label,
                "designation": exposure.designation,
                "spectral_class": record["spectral_class"],
                "constellation": record["constellation"],
                "seconds": exposure.seconds,
            }
        )
    return manifest
"""

source = open(PATH).read()
marker = "\n\ndef spectral_manifest("
if marker in source:
    source = source.split(marker)[0] + "\n"
open(PATH, "w").write(source.rstrip("\n") + "\n\n\n" + CODE.strip("\n") + "\n")
