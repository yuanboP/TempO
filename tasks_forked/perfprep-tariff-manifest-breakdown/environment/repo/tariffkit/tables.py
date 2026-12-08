"""Static reference data shared by the tariff modules."""

ZONES = ("A", "B", "C", "D", "E", "F")

# accessorial code -> (uplift in basis points, flat charge in cents)
ACCESSORIALS = {
    "LFT": (150, 1200),
    "RES": (0, 3500),
    "HAZ": (400, 2500),
    "APT": (75, 900),
    "IND": (0, 0),
    "OVR": (250, 4100),
}

# highest billable weight a published ladder covers
LADDER_CEILING_KG = 900


def basis(amount_cents, bps):
    """Apply a basis-point uplift to ``amount_cents``, rounding half up."""
    return (amount_cents * bps + 5000) // 10000
