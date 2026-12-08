"""Stock sail cuts used by tests and the loft floor."""

from clewloft.cloth import Cloth
from clewloft.panel import Panel
from clewloft.suit import Suit


CROSSCUT = Cloth(id="crosscut-7oz", width_mm=900, grams_per_m2=240)
RADIAL = Cloth(id="radial-5oz", width_mm=750, grams_per_m2=170)


def working_jib():
    """Two-panel working jib, luff-joined down the mitre."""
    mitre_luff = Panel(
        name="luff-mitre",
        luff_mm=6200,
        leech_mm=4100,
        foot_mm=2800,
        joins=frozenset({"leech"}),
    )
    mitre_leech = Panel(
        name="leech-mitre",
        luff_mm=4100,
        leech_mm=5800,
        foot_mm=2600,
        joins=frozenset({"luff"}),
    )
    return Suit(CROSSCUT, seam_mm=12, tabling_mm=28).add(mitre_luff).add(mitre_leech)


def crosscut_main(panels=4):
    """Cross-cut mainsail: *panels* broads, joined on foot/head."""
    if panels < 1:
        raise ValueError("need at least one panel")
    suit = Suit(CROSSCUT, seam_mm=14, tabling_mm=32)
    # Head narrows; foot is the widest broad.
    for i in range(panels):
        taper = i * 180
        joins = set()
        if i > 0:
            joins.add("luff")
        if i + 1 < panels:
            joins.add("leech")
        suit = suit.add(
            Panel(
                name="broad-%d" % (i + 1),
                luff_mm=max(400, 2400 - taper // 4),
                leech_mm=max(400, 2480 - taper // 5),
                foot_mm=max(400, 3200 - taper),
                joins=frozenset(joins),
            )
        )
    return suit


def radial_trysail(sectors=6):
    """Radial trysail: sectors share the clew, join on both radiating edges."""
    if sectors < 1:
        raise ValueError("need at least one sector")
    suit = Suit(RADIAL, seam_mm=10, tabling_mm=22)
    for i in range(sectors):
        joins = set()
        if i > 0:
            joins.add("luff")
        if i + 1 < sectors:
            joins.add("leech")
        suit = suit.add(
            Panel(
                name="sector-%d" % (i + 1),
                luff_mm=3600 + i * 40,
                leech_mm=3520 + i * 35,
                foot_mm=900 + (sectors - i) * 30,
                joins=frozenset(joins),
            )
        )
    return suit
