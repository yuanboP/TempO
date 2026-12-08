"""Resolving printed frame tags against the frames actually mounted.

Tags are stencilled by hand, so a tag read off a clipboard rarely matches the tag
recorded on the frame character for character.  Everything in the yard goes through
`normalise_tag` before comparing, and through `frame_lookup` to build the table it
compares against.
"""

_SEPARATORS = " -_./\\"


def normalise_tag(tag):
    """Fold a written tag down to its comparable form."""
    if tag is None:
        return ""
    cleaned = []
    for ch in str(tag):
        if ch in _SEPARATORS:
            continue
        cleaned.append(ch.lower())
    return "".join(cleaned)


def frame_lookup(hive):
    """Table every frame in `hive` under the tags it answers to.

    A frame answers to its full stencilled tag and to the bare serial at the end of
    it with leading zeroes stripped, which is what most clipboard notes carry.
    """
    table = {}
    for frame in hive.frames:
        full = normalise_tag(frame.tag)
        table[full] = frame
        serial = full
        while serial and serial[0].isalpha():
            serial = serial[1:]
        serial = serial.lstrip("0")
        if serial and serial not in table:
            table[serial] = frame
    return table


def find_frame(hive, tag):
    """Return the frame in `hive` answering to `tag`, or None."""
    return frame_lookup(hive).get(normalise_tag(tag))


def tags_of(hive):
    """Every stencilled tag mounted in `hive`, in slot order."""
    return [frame.tag for frame in hive.frames]
