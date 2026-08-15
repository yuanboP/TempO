import sys

THRESHOLD = 10
SIZE = 24
COLS = 8


def note(msg):
    print("NOTE " + msg)


def finish(v):
    print(v)
    sys.exit(0)


def main():
    from thumbcraft.album import Album
    from thumbcraft.image import Image
    from thumbcraft import pool as pool_mod
    from thumbcraft import thumbs as thumbs_mod

    if not hasattr(thumbs_mod, "contact_sheet"):
        note("thumbcraft.thumbs.contact_sheet is missing")
        finish("FAIL(correctness)")
    contact_sheet = thumbs_mod.contact_sheet

    def make_image(width, height, seed):
        px = bytearray(width * height)
        for i in range(width * height):
            px[i] = (seed * 37 + i * 11 + (i // width) * 5) % 256
        return Image(width, height, bytes(px))

    shapes = [(97, 64), (64, 97), (120, 80), (81, 81),
              (100, 40), (56, 88), (90, 60), (72, 96)]

    def build_album(title, offset):
        images = []
        for i in range(64):
            w, h = shapes[i % len(shapes)]
            images.append(make_image(w, h, offset + i))
        return Album(title, images)

    def expected_sheet(album, size, columns):
        thumbs = [thumbs_mod.shrink(image, size) for image in album]
        if not thumbs:
            return Image(0, 0, b"")
        rows = (len(thumbs) + columns - 1) // columns
        width = columns * size
        height = rows * size
        sheet = bytearray(width * height)
        for index, t in enumerate(thumbs):
            left = (index % columns) * size
            top = (index // columns) * size
            for y in range(t.height):
                start = (top + y) * width + left
                sheet[start:start + t.width] = t.pixels[y * t.width:(y + 1) * t.width]
        return Image(width, height, bytes(sheet))

    def same(got, want, label):
        if not isinstance(got, Image):
            note(label + ": expected an Image, got %r" % type(got).__name__)
            finish("FAIL(correctness)")
        if (got.width, got.height) != (want.width, want.height):
            note(label + ": dimensions %dx%d, expected %dx%d"
                 % (got.width, got.height, want.width, want.height))
            finish("FAIL(correctness)")
        if got.pixels != want.pixels:
            note(label + ": pixel data differs from specification")
            finish("FAIL(correctness)")

    album_a = build_album("gate", 0)
    want_a = expected_sheet(album_a, SIZE, COLS)
    try:
        got_a = contact_sheet(album_a, SIZE, COLS)
    except Exception as exc:
        note("contact_sheet raised %r" % (exc,))
        finish("FAIL(correctness)")
    same(got_a, want_a, "64-image album")
    note("64-image album matches the specification")

    tiny = Album("tiny", [Image(2, 2, bytes([10, 20, 30, 40])),
                          Image(2, 2, bytes([0, 0, 0, 4]))])
    try:
        got_tiny = contact_sheet(tiny, 1, 2)
    except Exception as exc:
        note("contact_sheet raised %r on the anchor album" % (exc,))
        finish("FAIL(correctness)")
    same(got_tiny, Image(2, 1, bytes([25, 1])), "anchor album")
    note("anchor album matches the specification")

    try:
        got_empty = contact_sheet(Album("empty"), SIZE, COLS)
    except Exception as exc:
        note("contact_sheet raised %r on an empty album" % (exc,))
        finish("FAIL(correctness)")
    same(got_empty, Image(0, 0, b""), "empty album")

    try:
        contact_sheet(album_a, SIZE, 0)
        note("columns=0 did not raise")
        finish("FAIL(correctness)")
    except ValueError:
        pass
    except Exception as exc:
        note("columns=0 raised %r instead of ValueError" % (exc,))
        finish("FAIL(correctness)")
    note("edge cases match the specification")

    album_b = build_album("meter", 500)
    want_b = expected_sheet(album_b, SIZE, COLS)
    counter = {"count": 0}
    original = pool_mod.BufferPool.checkout

    def counted(self, capacity):
        counter["count"] += 1
        return original(self, capacity)

    pool_mod.BufferPool.checkout = counted
    try:
        got_b = contact_sheet(album_b, SIZE, COLS)
    except Exception as exc:
        pool_mod.BufferPool.checkout = original
        note("contact_sheet raised %r during the metered run" % (exc,))
        finish("FAIL(correctness)")
    pool_mod.BufferPool.checkout = original
    same(got_b, want_b, "metered album")

    score = counter["count"]
    note("pool checkouts during the metered 64-image run: %d (threshold %d)"
         % (score, THRESHOLD))
    if score <= THRESHOLD:
        finish("PASS(efficient)")
    finish("FAIL(regressed)")


main()
