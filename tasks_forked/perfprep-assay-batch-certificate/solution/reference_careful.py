"""Reference implementation: applies itself to the repository."""

import io
import os

TARGET = os.path.join("assaylab", "certificate.py")

ADDITION = '''

def batch_certificate(batch, calibration=None):
    """Certificate envelope covering every specimen in a lot."""
    records = []
    with open_rig(calibration) as rig:
        for specimen in batch.specimens:
            records.append(certify_on(rig, specimen))
    return envelope(batch.lot, records)
'''


def main():
    with io.open(TARGET, "r", encoding="utf-8") as fh:
        source = fh.read()
    if "def batch_certificate(" in source:
        raise SystemExit("batch_certificate already present in %s" % TARGET)
    with io.open(TARGET, "w", encoding="utf-8") as fh:
        fh.write(source.rstrip("\n") + "\n" + ADDITION)
    print("applied careful reference to %s" % TARGET)


if __name__ == "__main__":
    main()
