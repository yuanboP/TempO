"""Apply the careful implementation of the share column."""

ROW_ANCHOR = '    entry = ctx.rollup.entry(crate.tag)\n    return {\n'

ROW_REPLACEMENT = """    entry = ctx.rollup.entry(crate.tag)
    gross = ctx.rollup.entry(ctx.root.tag).rolled_kg
    share = round(entry.rolled_kg / gross * 100.0, 2) if gross else 0.0
    return {
"""

KEY_ANCHOR = '        "sling": sling_for(ctx.rollup, crate.tag),\n'

KEY_REPLACEMENT = """        "sling": sling_for(ctx.rollup, crate.tag),
        "share": share,
"""

path = "liftplan/manifest.py"
src = open(path).read()
for anchor in (ROW_ANCHOR, KEY_ANCHOR):
    assert src.count(anchor) == 1, "anchor not found exactly once: %r" % anchor
src = src.replace(ROW_ANCHOR, ROW_REPLACEMENT)
src = src.replace(KEY_ANCHOR, KEY_REPLACEMENT)
open(path, "w").write(src)
print("patched " + path)
