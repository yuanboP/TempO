from pathlib import Path

p = Path("peatworks/restack.py")
text = p.read_text()
old = '''def preview_restack(clamp, slips):
    raise NotImplementedError("preview_restack")
'''
new = '''def preview_restack(clamp, slips):
    book = BrandBook()
    lift = clamp.head
    while lift is not None:
        sod = lift.sod
        if sod is not None:
            brand = sod.iron_brand()
            if brand:
                book.record(brand, sod)
        lift = lift.under

    paired = []
    for slip in slips:
        brand = slip.brand
        sod = None
        if brand:
            sod = book.claim(brand)
        paired.append(sod)
    return paired
'''
if old not in text:
    raise SystemExit("stub not found")
p.write_text(text.replace(old, new, 1))
