# warproom

Dressing plans for a hand-weaving shed.

    from warproom.pieces import parse_piece
    from warproom.runs import run_summary

    pieces = [parse_piece(line) for line in open("dressing-list.txt")]
    print(run_summary(pieces))

Run the tests with `python3 -m unittest discover`.
