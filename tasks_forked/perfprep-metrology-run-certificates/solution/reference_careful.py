"""Apply the settled-profile implementation of certify_batch."""

import io
import os

TARGET = os.path.join("caliper", "certificates.py")

ADDITION = '''

def certify_batch(model_id, readings):
    """Return certificates for a whole run of readings of ``model_id``."""
    profile = profiles.assemble_profile(model_id)

    certificates = []
    for position, reading in enumerate(readings, 1):
        certificate = _certificate(profile, reading)
        certificate["sequence"] = position
        certificates.append(certificate)
    return certificates
'''

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

assert "def certify_batch(" not in source, "certify_batch already present"

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("patched %s (careful)" % TARGET)
