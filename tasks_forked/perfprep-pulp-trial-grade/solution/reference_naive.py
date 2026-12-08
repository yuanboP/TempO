"""Self-applying reference: reuse lab_tray for every lot."""

from pathlib import Path

OLD = '''    def trial_cook(self, recipe_text: str, lots: Iterable[ChipLot]) -> list[CookResult]:
        raise NotImplementedError("trial_cook")
'''

NEW = '''    def trial_cook(self, recipe_text: str, lots: Iterable[ChipLot]) -> list[CookResult]:
        return [self.lab_tray(recipe_text, lot) for lot in lots]
'''

path = Path("furnish/kitchen.py")
text = path.read_text()
if OLD not in text:
    raise SystemExit("naive: trial_cook stub not found")
path.write_text(text.replace(OLD, NEW, 1))
print("applied naive")
