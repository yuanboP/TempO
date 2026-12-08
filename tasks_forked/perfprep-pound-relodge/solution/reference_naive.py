from pathlib import Path

path = Path("waledock/desk.py")
text = path.read_text()
old_import = "from waledock.clearance import score_craft"
new_import = "from waledock.clearance import relodge_against_circular, score_craft"
if old_import not in text:
    raise SystemExit("import line not found")
text = text.replace(old_import, new_import, 1)
anchor = "    def away_craft(self, craft_id: str) -> Craft:"
method = '''    def relodge_packet(self, holds):
        tickets = []
        for hold in holds:
            if hold.craft_id not in self._away:
                raise UnknownCraft(hold.craft_id)
            tickets.append(relodge_against_circular(hold, self.circular))
        return tickets

    def away_craft(self, craft_id: str) -> Craft:'''
if anchor not in text:
    raise SystemExit("anchor not found")
text = text.replace(anchor, method, 1)
path.write_text(text)
print("applied naive")
