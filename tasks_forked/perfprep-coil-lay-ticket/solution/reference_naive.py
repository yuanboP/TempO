from pathlib import Path

path = Path("ropewalk/walk.py")
text = path.read_text()
if "def ticket_coil" in text:
    raise SystemExit("ticket_coil already present")

old_import = "from ropewalk import jack, strands\n"
if old_import not in text:
    raise SystemExit("walk.py imports have changed")
text = text.replace(old_import, "from ropewalk import desk, jack, strands\n", 1)

marker = '''    def count_strands(self, yarns):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return [spec.strand_count for spec in specs]
'''
if marker not in text:
    raise SystemExit("count_strands not found")

method = '''    def count_strands(self, yarns):
        card = jack.press_card(self.table)
        specs = [strands.read_lay(y, card) for y in yarns]
        return [spec.strand_count for spec in specs]

    def ticket_coil(self, yarns):
        return strands.CoilTicket([desk.line_for(self.table, yarn) for yarn in yarns])
'''
path.write_text(text.replace(marker, method, 1))
