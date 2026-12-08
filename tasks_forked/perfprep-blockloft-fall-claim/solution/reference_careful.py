from pathlib import Path

path = Path("blockloft/loft.py")
src = path.read_text()
old = '''def eligible_purchases(loft, fall):
    """Return FallHit values for every hung purchase that accepts fall."""
    raise NotImplementedError("eligible_purchases")
'''
new = '''def eligible_purchases(loft, fall):
    """Return FallHit values for every hung purchase that accepts fall."""
    hits = []
    for purchase in loft.hung():
        compiled = purchase.reeve
        binds = compiled.match(fall)
        if binds is None:
            continue
        hit = FallHit(
            tag=purchase.tag,
            recipe=purchase.recipe,
            binds=dict(binds),
        )
        hits.append(hit)
    return hits
'''
if old not in src:
    raise SystemExit("eligible_purchases stub not found")
path.write_text(src.replace(old, new, 1))
