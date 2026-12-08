"""Self-applying reference: bind the guest recipe once, then apply it."""

from pathlib import Path

OLD = '''    def trial_cook(self, recipe_text: str, lots: Iterable[ChipLot]) -> list[CookResult]:
        raise NotImplementedError("trial_cook")
'''

NEW = '''    def trial_cook(self, recipe_text: str, lots: Iterable[ChipLot]) -> list[CookResult]:
        sheet = compile_sheet(recipe_text)
        cooked = []
        for lot in lots:
            cooked.append(apply_sheet(sheet, lot))
        return cooked
'''

path = Path("furnish/kitchen.py")
text = path.read_text()
if OLD not in text:
    raise SystemExit("careful: trial_cook stub not found")
path.write_text(text.replace(OLD, NEW, 1))
print("applied careful")
