from pathlib import Path

TARGET = Path("rivenloft/tickets.py")

NEEDLE = (
    "def loose_cluster_run(cluster):\n"
    '    """Quote a cluster that has not been raised into a cask."""\n'
    "    return run_of(cluster)\n"
)

BODY = """
def jointing_ticket(cask):
    raise_cask(cask)
    ticket = {}
    for piece in walk_pieces(cask):
        ticket[piece.mark] = piece.run
    return ticket
"""


def main():
    text = TARGET.read_text()
    if NEEDLE not in text:
        raise SystemExit("tickets.py does not look like the shop original")
    if "def jointing_ticket(" in text:
        raise SystemExit("jointing_ticket already present")
    TARGET.write_text(text.replace(NEEDLE, NEEDLE + "\n" + BODY, 1))


if __name__ == "__main__":
    main()
