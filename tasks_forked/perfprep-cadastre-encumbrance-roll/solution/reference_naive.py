import io, os, re

PATH = os.path.join("cadastre", "roll.py")

BODY = '''def build_encumbrance_roll(registry, survey):
    """One line per standing, unvacated parcel with its total held amount."""
    lines = []
    for entry in survey.standing():
        parcel = registry.resolve(entry.code)
        if parcel["status"] == "vacated":
            continue
        lines.append(
            {
                "code": entry.code,
                "holder": parcel["holder"],
                "band": parcel["band"],
                "encumbered": sum(hold.amount for hold in entry.holds),
            }
        )
    lines.sort(key=lambda line: (-line["encumbered"], line["code"]))
    return lines
'''

with io.open(PATH, encoding="utf-8") as fh:
    src = fh.read()
src = re.split(r"\ndef build_encumbrance_roll\(", src)[0].rstrip("\n")
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src + "\n\n\n" + BODY)
print("applied naive ->", PATH)
