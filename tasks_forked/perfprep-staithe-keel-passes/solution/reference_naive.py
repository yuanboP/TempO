from pathlib import Path

p = Path("staithe/yard.py")
text = p.read_text()
needle = "    def spout_over(self, berth):\n"
method = '''    def issue_keel_passes(self, wagons):
        faces = []
        for wagon in wagons:
            board = rule_board(self)
            fill_board(board, wagon, face="pass")
            faces.append(detach_face(board))
        return faces

'''
if "def issue_keel_passes" not in text:
    if needle not in text:
        raise SystemExit("insert point missing")
    text = text.replace(needle, method + needle, 1)
    p.write_text(text)
