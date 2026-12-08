import io, os, sys

PATH = os.path.join("cellarworks", "racking.py")
ANCHOR = "    def rotation_order(self, rack):"

METHOD = """    def drift_audit(self, rack):
        out = []
        for code in rack.codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            curve = self.snapshot.curve(code)
            seasons = min(rack.seasons, len(curve))
            drift = round(
                sum(curve[:seasons]) * (profile.oak_index / 10.0)
                - profile.residue * (profile.strength / 100.0),
                3,
            )
            if drift > rack.tolerance:
                out.append((code, drift))
        out.sort(key=lambda row: (-row[1], row[0]))
        return out

"""

with io.open(PATH, encoding="utf-8") as handle:
    src = handle.read()
if "def drift_audit" in src:
    sys.exit(0)
if ANCHOR not in src:
    sys.stderr.write("anchor missing\n")
    sys.exit(1)
src = src.replace(ANCHOR, METHOD + ANCHOR, 1)
with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(src)
