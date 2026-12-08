from pathlib import Path

ADD = """

def collapse_tickets(tickets):
    if not tickets:
        return []
    book = BoltBook(tickets)
    seen = set()
    out = []
    for withy in tickets:
        reading = book.flex(withy)
        if reading in seen:
            continue
        seen.add(reading)
        out.append(withy)
    return out
"""

path = Path("osiery/tickets.py")
text = path.read_text()
if "def collapse_tickets" not in text:
    path.write_text(text.rstrip() + "\n" + ADD)
