from pathlib import Path

path = Path("limeworks/kiln.py")
text = path.read_text()
if "def fire_ticket" in text:
    raise SystemExit(0)
anchor = "    # -- yard tickets that never enter the book --\n"
method = '''
    def fire_ticket(self, source: str, load: StoneLoad) -> DrawSheet:
        key = ("yard-ticket", source)
        dressing = self._dressed.get(key)
        if dressing is None:
            dressing = dress.dress_charge(source, self.yard)
            self._dressed[key] = dressing
        return issue_draw(dressing, load)
'''
if anchor not in text:
    raise SystemExit("anchor missing in limeworks/kiln.py")
path.write_text(text.replace(anchor, anchor + method, 1))
