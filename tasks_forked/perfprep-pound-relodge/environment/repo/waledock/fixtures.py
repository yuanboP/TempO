from waledock.circulars import Circular, GaugeLog, LockPlate, PoundSpec
from waledock.types import CargoUnit, Craft, Hold


def week_circular(cid: str = "circ-w14", week: str = "w14") -> Circular:
    upper = PoundSpec(
        id="upper",
        name="Upper pound",
        datum_offset=0.15,
        gauges=(
            GaugeLog(
                station="U-east",
                readings=(
                    (0, 7.40),
                    (240, 7.55),
                    (720, 7.20),
                    (1440, 7.35),
                    (2160, 7.10),
                    (2880, 7.25),
                    (4320, 7.30),
                    (5760, 7.15),
                    (7200, 7.40),
                    (8640, 7.22),
                    (10080, 7.28),
                ),
            ),
            GaugeLog(
                station="U-west",
                readings=(
                    (0, 7.35),
                    (360, 7.48),
                    (900, 7.18),
                    (1800, 7.05),
                    (3000, 7.12),
                    (4500, 7.40),
                    (6000, 7.08),
                    (7800, 7.26),
                    (9600, 7.19),
                    (10080, 7.21),
                ),
            ),
        ),
    )
    lower = PoundSpec(
        id="lower",
        name="Lower pound",
        datum_offset=0.05,
        gauges=(
            GaugeLog(
                station="L-cut",
                readings=(
                    (0, 6.10),
                    (480, 6.25),
                    (960, 5.95),
                    (1920, 6.00),
                    (2880, 5.80),
                    (3840, 5.90),
                    (5040, 6.05),
                    (6720, 5.85),
                    (8400, 6.00),
                    (10080, 5.92),
                ),
            ),
            GaugeLog(
                station="L-tail",
                readings=(
                    (0, 6.00),
                    (600, 6.15),
                    (1200, 5.88),
                    (2400, 5.75),
                    (3600, 5.82),
                    (5400, 5.98),
                    (7200, 5.70),
                    (9000, 5.86),
                    (10080, 5.90),
                ),
            ),
        ),
    )
    side = PoundSpec(
        id="sidearm",
        name="Side arm",
        datum_offset=0.20,
        gauges=(
            GaugeLog(
                station="S-wharf",
                readings=(
                    (0, 8.10),
                    (1440, 8.00),
                    (2880, 7.85),
                    (4320, 7.95),
                    (5760, 7.80),
                    (7200, 8.05),
                    (8640, 7.90),
                    (10080, 8.00),
                ),
            ),
        ),
    )
    plate = LockPlate(
        lock_id="wale-3",
        chamber_beam=4.25,
        chamber_length=22.0,
        notch={"upper": 0.10, "lower": 0.05, "sidearm": 0.00},
    )
    return Circular(
        id=cid,
        week=week,
        interval_minutes=15,
        horizon_minutes=10080,
        plate=plate,
        pounds=(upper, lower, side),
    )


def dry_circular() -> Circular:
    """A circular whose sills sit well below the ordinary week."""
    base = week_circular(cid="circ-dry", week="w15")
    plate = LockPlate(
        lock_id="wale-3",
        chamber_beam=4.25,
        chamber_length=22.0,
        notch={"upper": -1.80, "lower": -1.40, "sidearm": -2.00},
    )
    return Circular(
        id=base.id,
        week=base.week,
        interval_minutes=base.interval_minutes,
        horizon_minutes=base.horizon_minutes,
        plate=plate,
        pounds=base.pounds,
    )


def sample_craft(cid: str, draft: float, beam: float = 3.4, pound_id: str = "upper") -> Craft:
    return Craft(id=cid, name="craft-{0}".format(cid), draft=draft, beam=beam, pound_id=pound_id)


def hold_for(craft: Craft, hid: str, reliefs) -> Hold:
    units = tuple(CargoUnit(label="u{0}".format(i), draught_relief=r) for i, r in enumerate(reliefs))
    return Hold(id=hid, craft=craft, units=units)
