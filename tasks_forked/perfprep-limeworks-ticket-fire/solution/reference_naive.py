from pathlib import Path

path = Path("limeworks/kiln.py")
text = path.read_text()
if "def fire_ticket" in text:
    raise SystemExit(0)
anchor = "    # -- yard tickets that never enter the book --\n"
method = '''
    def fire_ticket(self, source: str, load: StoneLoad) -> DrawSheet:
        return issue_draw(self.from_ticket(source), load)
'''
if anchor not in text:
    raise SystemExit("anchor missing in limeworks/kiln.py")
path.write_text(text.replace(anchor, anchor + method, 1))
