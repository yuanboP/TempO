"""Self-applying script: map the existing one-coil inspect helper."""
from pathlib import Path

path = Path("hawser/mill.py")
text = path.read_text()
if "def coil_tickets(" in text:
    raise SystemExit(0)
path.write_text(
    text
    + """


def coil_tickets(job, coils):
    return [inspect_coil(job, coil) for coil in coils]
"""
)
