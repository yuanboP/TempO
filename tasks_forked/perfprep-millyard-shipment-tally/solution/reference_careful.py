import pathlib

ADDITION = """

def tally_shipment(bench, bands, boards):
    # one line per board for the bill of lading
    ready = [(band.name, bench.program_for(band.rule)) for band in bands]
    tally = []
    for board in boards:
        landed = None
        for name, program in ready:
            if program.run(board):
                landed = name
                break
        tally.append((board.tag, landed))
    return tally
"""

path = pathlib.Path("millyard/grading.py")
text = path.read_text()
if "def tally_shipment" not in text:
    path.write_text(text.rstrip("\n") + "\n" + ADDITION)
