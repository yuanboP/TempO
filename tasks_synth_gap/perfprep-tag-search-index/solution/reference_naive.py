LINES = [
    "    def matching_all(self, tags):",
    '        """Return the notes carrying every tag in `tags`, oldest first."""',
    "        wanted = set(tags)",
    "        if not wanted:",
    '            raise ValueError("matching_all needs at least one tag")',
    "        return [made for made in self._notes.values() if wanted <= made.tags]",
    "",
]
METHOD = "\n".join(LINES) + "\n"

PATH = "inkwell/store.py"
with open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
ANCHOR = "    def rail(self):"
if ANCHOR not in src:
    raise SystemExit("anchor not found in " + PATH)
src = src.replace(ANCHOR, METHOD + ANCHOR, 1)
with open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
