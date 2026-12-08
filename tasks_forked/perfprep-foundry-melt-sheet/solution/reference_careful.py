import pathlib

path = pathlib.Path("crucible/session.py")
src = path.read_text(encoding="utf-8")
assert "def melt_sheet" not in src, "melt_sheet already present"
assert src.rstrip().endswith("return out"), "unexpected tail in session.py"
method = '    def melt_sheet(self, order):\n        """One house line per line item, with its batch count."""\n        book = self.grade_book(order.vendor)\n        lines = []\n        for item in order.items:\n            entry = book.entry(item.code)\n            lines.append("%s x%d" % (render(entry), item.batches))\n        return lines\n'
path.write_text(src.rstrip("\n") + "\n\n" + method, encoding="utf-8")
print("patched crucible/session.py")
