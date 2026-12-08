"""A deterministic demonstration vault used by the tests."""

from .terminal import Chamber, ColdTerminal, Lot

TAXA = (
    "Hordeum vulgare",
    "Triticum dicoccum",
    "Lens culinaris",
    "Phaseolus lunatus",
    "Sorghum bicolor",
    "Avena strigosa",
    "Cicer arietinum",
    "Setaria italica",
)

LABELS = (
    "North annex",
    "North annex low bay",
    "East run",
    "East run low bay",
    "South run",
    "South run low bay",
    "West annex",
    "West annex low bay",
    "Rock cut A",
    "Rock cut B",
    "Old shed",
    "Old shed lean-to",
)


def _steps(seed, count):
    """A fixed pseudo-random walk so the demo vault never moves."""
    value = seed
    out = []
    for _ in range(count):
        value = (value * 1103515245 + 12345) % 2147483648
        out.append(value)
    return out


def demo_records():
    """The chamber and lot records the demo vault is built from."""
    chambers = [
        Chamber(
            code="C%02d" % (index + 1),
            label=LABELS[index],
            setpoint_c=-18.0 + (index % 3),
            decommissioned=index >= 10,
        )
        for index in range(12)
    ]

    lots = []
    draws = _steps(20260819, 240)
    cursor = 0
    for number in range(60):
        chamber_index = number % 12
        code = "C%02d" % (chamber_index + 1)
        # C09 was emptied for a rack rebuild and never restocked.
        if code == "C09":
            continue
        a, b, c, d = draws[cursor:cursor + 4]
        cursor += 4
        lots.append(
            Lot(
                lot_id="L%04d" % (1000 + number),
                chamber=code,
                taxon=TAXA[a % len(TAXA)],
                seeds=200 + (b % 1800),
                last_test_day=900 + (c % 2600),
                germination_pct=round(41.0 + (d % 5900) / 100.0, 1),
                # every lot in C10 came back off a failed shipment
                quarantined=(code == "C10") or (a % 17 == 0),
            )
        )
    return chambers, lots


def demo_vault():
    """A terminal wired to the demo records."""
    chambers, lots = demo_records()
    return ColdTerminal(chambers, lots)
