"""Box-filter downscaling."""


def reduce_into(image, tw, th, out):
    """Reduce image to tw x th, writing the result into out."""
    if tw < 1 or th < 1:
        raise ValueError("target must be at least 1x1")
    if tw > image.width or th > image.height:
        raise ValueError("reduce_into only shrinks")
    if len(out) < tw * th:
        raise ValueError("output buffer too small")
    w, h, px = image.width, image.height, image.pixels
    for ty in range(th):
        y0 = ty * h // th
        y1 = max(y0 + 1, (ty + 1) * h // th)
        for tx in range(tw):
            x0 = tx * w // tw
            x1 = max(x0 + 1, (tx + 1) * w // tw)
            total = 0
            for y in range(y0, y1):
                row = y * w
                for x in range(x0, x1):
                    total += px[row + x]
            out[ty * tw + tx] = total // ((y1 - y0) * (x1 - x0))
