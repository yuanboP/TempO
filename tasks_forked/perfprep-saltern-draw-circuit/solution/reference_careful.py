from pathlib import Path

MARKER = "def draw_circuit"
FUNC = """

def draw_circuit(spec, ponds):
    if not ponds:
        return []
    plan = cascade.bind_cascade(spec)
    tickets = []
    for pond in ponds:
        tickets.append(plan.apply(pond))
    return tickets
"""

path = Path("saltern/desk.py")
text = path.read_text()
if MARKER in text:
    text = text.split(MARKER)[0].rstrip() + "\n"
path.write_text(text.rstrip() + FUNC)
