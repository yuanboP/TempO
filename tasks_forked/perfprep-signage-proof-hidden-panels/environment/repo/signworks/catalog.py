"""The stencil catalog: sheet sources and the revision each one is at."""

from .errors import UnknownSheet

_SHEETS = {
    "atrium-north": (
        7,
        '\n'.join([
            'sheet "Atrium North"',
            'panel crest width=34',
            '  line "{campus}" case=upper align=center',
            '  rule glyph=~',
            'panel body width=34',
            '  line "Level {level} - {wing} Wing"',
            '  line "Rooms {room_range}"',
            'panel foot width=34',
            '  rule',
            '  line "ref {code}" align=right',
            '',
        ]),
    ),
    "dock-east": (
        3,
        '\n'.join([
            'sheet "Loading Dock East"',
            'panel crest width=28',
            '  line "{campus} DOCKS" case=upper',
            'panel body width=28',
            '  line "Bay {bay} - {hours}"',
            '  rule glyph=.',
            '  line "Marshal {warden}"',
            'panel foot width=28',
            '  line "ref {code}"',
            '',
        ]),
    ),
    "clinic-west": (
        11,
        '\n'.join([
            'sheet "West Clinic"',
            '# the crest is shared with the atrium sheets',
            'panel crest width=40',
            '  line "{campus}" case=upper align=center',
            '  rule',
            'panel body width=40',
            '  line "{department}" case=upper',
            '  line "Level {level}, rooms {room_range}"',
            '  line "Reception {hours}"',
            'panel notice width=40',
            '  rule glyph=*',
            '  line "Quiet zone" align=center',
            'panel foot width=40',
            '  line "ref {code}" align=right',
            '',
        ]),
    ),
}


def sheet_names():
    """Every sheet name in the catalog, sorted."""
    return tuple(sorted(_SHEETS))


def stencil_source(name):
    """The raw stencil text filed under ``name``."""
    try:
        return _SHEETS[name][1]
    except KeyError:
        raise UnknownSheet(name)


def revision(name):
    """The revision number the catalog currently holds for ``name``."""
    try:
        return _SHEETS[name][0]
    except KeyError:
        raise UnknownSheet(name)


def file_sheet(name, text):
    """Store ``text`` under ``name``, bumping its revision."""
    previous = _SHEETS.get(name)
    number = 1 if previous is None else previous[0] + 1
    _SHEETS[name] = (number, text)
    return number
