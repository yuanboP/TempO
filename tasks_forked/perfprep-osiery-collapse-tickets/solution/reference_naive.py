from pathlib import Path

ADD = """

def collapse_tickets(tickets):
    out = []
    for withy in tickets:
        if not any(same_flex(withy, kept) for kept in out):
            out.append(withy)
    return out
"""

path = Path("osiery/tickets.py")
text = path.read_text()
if "def collapse_tickets" not in text:
    path.write_text(text.rstrip() + "\n" + ADD)
