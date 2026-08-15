FUNC = """

def contact_sheet(album, size, columns):
    \"\"\"Lay out a thumbnail of every album image on one page.\"\"\"
    if columns < 1:
        raise ValueError("columns must be positive")
    thumbs = []
    buf = scratch.checkout(size * size)
    try:
        for image in album:
            tw, th = fit(image, size)
            reduce_into(image, tw, th, buf)
            thumbs.append(Image(tw, th, bytes(buf[:tw * th])))
    finally:
        scratch.restore(buf)
    if not thumbs:
        return Image(0, 0, b"")
    rows = (len(thumbs) + columns - 1) // columns
    width = columns * size
    height = rows * size
    sheet = bytearray(width * height)
    for index, thumb in enumerate(thumbs):
        left = (index % columns) * size
        top = (index // columns) * size
        for y in range(thumb.height):
            start = (top + y) * width + left
            sheet[start:start + thumb.width] = thumb.pixels[y * thumb.width:(y + 1) * thumb.width]
    return Image(width, height, bytes(sheet))
"""

with open("thumbcraft/thumbs.py", "a") as fh:
    fh.write(FUNC)

path = "thumbcraft/__init__.py"
with open(path) as fh:
    text = fh.read()
text = text.replace("from .thumbs import fit, shrink",
                    "from .thumbs import contact_sheet, fit, shrink")
with open(path, "w") as fh:
    fh.write(text)
