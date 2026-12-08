from saltern.brine import bittern_left, stone_yield
from saltern.types import CrystalCut, Skim


def rake_pan(works, pans):
    tray = works.tray
    lifts = []
    for pan in pans:
        tray.scrape()
        tray.receive(pan.brine)
        tray.settle(pan.hours)
        tray.grade(pan.cut)
        lifts.append(
            CrystalCut(
                pan=pan.name,
                grade=tray.reading(),
                yield_stone=stone_yield(_pan_weight(pan), tray.reading()),
            )
        )
    works.book.extend(lifts)
    return lifts


def cut_crystal(works, pan):
    return rake_pan(works, [pan])[0]


def bag_sample(works, pans):
    tray = works.tray
    samples = []
    for pan in pans:
        tray.scrape()
        tray.receive(pan.brine)
        tray.settle(pan.hours)
        tray.grade(pan.cut)
        samples.append(
            {
                "pan": pan.name,
                "grade": tray.reading(),
                "brand": works.brand,
            }
        )
    return samples


def skim_bittern(works, pans):
    tray = works.tray
    skims = []
    for pan in pans:
        tray.scrape()
        tray.receive(pan.brine)
        tray.settle(pan.hours)
        tray.grade(pan.cut)
        skims.append(
            Skim(
                pan=pan.name,
                bittern=bittern_left(pan.brine, pan.hours, tray.reading()),
                grade=tray.reading(),
            )
        )
    return skims


def _pan_weight(pan):
    return round(4.0 + pan.brine * 0.15 + pan.hours * 0.05, 3)


def tag_lots(works, rakes):
    """Issue a lot tag for each rake, in order."""
    raise NotImplementedError("tag_lots")
