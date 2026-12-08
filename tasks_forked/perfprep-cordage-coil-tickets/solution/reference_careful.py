"""Self-applying script: hoist schedule_lay, then ticket each coil."""
from pathlib import Path

path = Path("hawser/mill.py")
text = path.read_text()
if "def coil_tickets(" in text:
    raise SystemExit(0)
path.write_text(
    text
    + """


def coil_tickets(job, coils):
    if job._program is None:
        job._program = lay.schedule_lay(job.spec)
    program = job._program
    tickets = []
    for coil in coils:
        tickets.append(lay.apply_program(program, coil))
    return tickets
"""
)
