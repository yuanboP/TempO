"""Encode a range book's field roll as a byte blob."""


def encode_roll(specs):
    lines = []
    for spec in specs:
        lines.append("B|%s|%s|%s" % (spec.code, spec.iron, spec.position))
        for mark in spec.earmarks:
            lines.append("E|%s|%s" % (mark.ear, mark.style))
        lines.append("O|%s|%s" % (spec.owner, spec.ranch))
        lines.append("X|")
    return "\n".join(lines).encode("utf-8")


def parse_lines(blob):
    text = blob.decode("utf-8")
    if not text:
        return []
    return text.split("\n")
