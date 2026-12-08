from pathlib import Path

path = Path("oastdeck/deck.py")
src = path.read_text()
needle = """    def dry_named(self, name: str, lot: HopLot) -> DryRecord:
        return write_record(self.pull_card(name), lot)
"""
insert = """    def dry_named(self, name: str, lot: HopLot) -> DryRecord:
        return write_record(self.pull_card(name), lot)

    def dry_scrawl(self, scrawl: str, lot: HopLot) -> DryRecord:
        key = "\\x1ewritten\\x1e" + scrawl
        if key not in self._rack:
            self._rack[key] = transcribe_card(scrawl)
        return write_record(self._rack[key], lot)
"""
if needle not in src:
    raise SystemExit("oastdeck/deck.py: expected dry_named block missing")
if "def dry_scrawl" in src:
    path.write_text(src)
else:
    path.write_text(src.replace(needle, insert, 1))
