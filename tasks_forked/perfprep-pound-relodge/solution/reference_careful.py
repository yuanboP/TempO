from pathlib import Path

path = Path("waledock/desk.py")
text = path.read_text()
old_import = "from waledock.types import Craft, PassageScore, Refused, UnknownCraft"
new_import = (
    "from waledock.types import Craft, EmptyHold, PassageScore, "
    "Refused, RelodgeTicket, UnknownCraft"
)
if old_import not in text:
    raise SystemExit("import line not found")
text = text.replace(old_import, new_import, 1)
anchor = "    def away_craft(self, craft_id: str) -> Craft:"
method = '''    def relodge_packet(self, holds):
        tickets = []
        book = self.book
        for hold in holds:
            if hold.craft_id not in self._away:
                raise UnknownCraft(hold.craft_id)
            if not hold.units:
                raise EmptyHold(hold.id)
            relief = 0.0
            for unit in hold.units:
                relief += unit.draught_relief
            draft = hold.craft.draft - relief
            if draft < 0.0:
                draft = 0.0
            reduced = Craft(
                id=hold.craft.id,
                name=hold.craft.name,
                draft=draft,
                beam=hold.craft.beam,
                pound_id=hold.craft.pound_id,
            )
            score = score_craft(reduced, book)
            tickets.append(
                RelodgeTicket(
                    hold_id=hold.id,
                    craft_id=hold.craft_id,
                    pound_id=score.pound_id,
                    draft=score.draft,
                    beam=score.beam,
                    sill_water=score.sill_water,
                    chamber_beam=score.chamber_beam,
                    clears=score.clears,
                    headroom=score.headroom,
                    sill_margin=score.sill_margin,
                )
            )
        return tickets

    def away_craft(self, craft_id: str) -> Craft:'''
if anchor not in text:
    raise SystemExit("anchor not found")
text = text.replace(anchor, method, 1)
path.write_text(text)
print("applied careful")
