from pathlib import Path

RAKES = Path("saltern/rakes.py")
INIT = Path("saltern/__init__.py")

STUB = '''def tag_lots(works, rakes):
    """Issue a lot tag for each rake, in order."""
    raise NotImplementedError("tag_lots")
'''

IMPL = '''def tag_lots(works, rakes):
    """Issue a lot tag for each rake, in order."""
    from saltern.tray import tray_for

    tags = []
    for rake in rakes:
        tray = tray_for(works)
        tray.receive(rake.baume)
        tray.settle(rake.hours)
        tray.grade(rake.cut)
        tags.append(tray.stamp(works.brand, rake))
    return tags
'''

src = RAKES.read_text()
if STUB not in src:
    raise SystemExit("tag_lots stub not found")
RAKES.write_text(src.replace(STUB, IMPL, 1))

init = INIT.read_text()
init = init.replace(
    "from saltern.rakes import bag_sample, cut_crystal, rake_pan, skim_bittern",
    "from saltern.rakes import bag_sample, cut_crystal, rake_pan, skim_bittern, tag_lots",
)
init = init.replace(
    '    "skim_bittern",\n    "tray_factor",',
    '    "skim_bittern",\n    "tag_lots",\n    "tray_factor",',
)
INIT.write_text(init)
