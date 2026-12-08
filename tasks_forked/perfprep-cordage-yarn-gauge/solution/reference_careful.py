from pathlib import Path

TARGET = Path("cordage/proof.py")
NEEDLE = "def ticket_load(ticket):"
INSERT = '''def gauge_yarn(walk, alley_id, sample):
    if sample.diameter_mm <= 0:
        raise InvalidSample("diameter_mm must be greater than zero")
    berth = walk.berth_named(alley_id)
    jenny = walk.jenny_for(berth)
    residual = jenny.twist_against(sample.diameter_mm, sample.fibre)
    return YarnGauge(sample.tag, sample.diameter_mm, residual, jenny.serial)


'''

src = TARGET.read_text()
if "def gauge_yarn" not in src:
    if NEEDLE not in src:
        raise SystemExit("cordage/proof.py is missing ticket_load")
    src = src.replace(NEEDLE, INSERT + NEEDLE, 1)
    src = src.replace(
        "from cordage.types import ProofTicket",
        "from cordage.exceptions import InvalidSample\n"
        "from cordage.types import ProofTicket, YarnGauge",
        1,
    )
    TARGET.write_text(src)
print("applied careful gauge_yarn")
