from pathlib import Path

MARKER = "def draw_circuit"
FUNC = """

def draw_circuit(spec, ponds):
    return [draw_pond(spec, pond) for pond in ponds]
"""

path = Path("saltern/desk.py")
text = path.read_text()
if MARKER in text:
    text = text.split(MARKER)[0].rstrip() + "\n"
path.write_text(text.rstrip() + FUNC)
