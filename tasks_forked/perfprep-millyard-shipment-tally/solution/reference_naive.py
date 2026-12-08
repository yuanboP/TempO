import pathlib

ADDITION = """

def tally_shipment(bench, bands, boards):
    # one line per board for the bill of lading
    tally = []
    for board in boards:
        landed = None
        for band in bands:
            if rules.accepts(band.rule, board):
                landed = band.name
                break
        tally.append((board.tag, landed))
    return tally
"""

path = pathlib.Path("millyard/grading.py")
text = path.read_text()
if "def tally_shipment" not in text:
    path.write_text(text.rstrip("\n") + "\n" + ADDITION)
