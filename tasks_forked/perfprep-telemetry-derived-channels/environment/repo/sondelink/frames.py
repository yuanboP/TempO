"""Raw frame handling: the bytes-on-the-wire side of a sonde stream."""


class ShortFrame(ValueError):
    """Raised when a frame carries fewer slots than the layout expects."""


def parse_frame(line):
    """Turn one comma separated telemetry line into a tuple of raw counts."""
    parts = [p.strip() for p in line.split(",") if p.strip()]
    return tuple(int(p) for p in parts)


def parse_stream(text):
    """Parse a whole capture, skipping blank lines and ``#`` comments."""
    frames = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        frames.append(parse_frame(line))
    return frames


def check_width(frame, width):
    if len(frame) < width:
        raise ShortFrame("frame carries %d slots, layout wants %d" % (len(frame), width))
    return frame
