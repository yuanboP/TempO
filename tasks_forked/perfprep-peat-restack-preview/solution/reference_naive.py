from pathlib import Path

p = Path("peatworks/restack.py")
text = p.read_text()
if "from peatworks.find import find_sod" not in text:
    text = text.replace(
        "from peatworks.sod import Sod\n",
        "from peatworks.find import find_sod\nfrom peatworks.sod import Sod\n",
        1,
    )
old = '''def preview_restack(clamp, slips):
    raise NotImplementedError("preview_restack")
'''
new = '''def preview_restack(clamp, slips):
    used = set()
    paired = []
    for slip in slips:
        sod = find_sod(clamp.head, slip.brand, used)
        if sod is not None:
            used.add(id(sod))
        paired.append(sod)
    return paired
'''
if old not in text:
    raise SystemExit("stub not found")
p.write_text(text.replace(old, new, 1))
