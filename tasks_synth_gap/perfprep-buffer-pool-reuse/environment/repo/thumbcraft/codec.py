"""Binary PGM (P5) encode and decode."""

from .image import Image


def encode(image):
    header = b"P5\n%d %d\n255\n" % (image.width, image.height)
    return header + image.pixels


def decode(data):
    if not data.startswith(b"P5"):
        raise ValueError("not a binary PGM")
    fields = []
    pos = 2
    while len(fields) < 3:
        while pos < len(data) and data[pos:pos + 1].isspace():
            pos += 1
        if data[pos:pos + 1] == b"#":
            while pos < len(data) and data[pos] != 0x0A:
                pos += 1
            continue
        start = pos
        while pos < len(data) and not data[pos:pos + 1].isspace():
            pos += 1
        fields.append(int(data[start:pos]))
    width, height, maxval = fields
    if maxval != 255:
        raise ValueError("only 8-bit PGM supported")
    pos += 1
    pixels = data[pos:pos + width * height]
    if len(pixels) != width * height:
        raise ValueError("truncated pixel data")
    return Image(width, height, pixels)
