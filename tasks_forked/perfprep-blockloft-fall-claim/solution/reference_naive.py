from pathlib import Path

path = Path("blockloft/loft.py")
src = path.read_text()
old = '''def eligible_purchases(loft, fall):
    """Return FallHit values for every hung purchase that accepts fall."""
    raise NotImplementedError("eligible_purchases")
'''
new = '''def eligible_purchases(loft, fall):
    """Return FallHit values for every hung purchase that accepts fall."""
    from blockloft.reeve import reeve_matches
    return [
        FallHit(p.tag, p.recipe, dict(b))
        for p in loft.hung()
        if (b := reeve_matches(p.recipe, fall)) is not None
    ]
'''
if old not in src:
    raise SystemExit("eligible_purchases stub not found")
path.write_text(src.replace(old, new, 1))
