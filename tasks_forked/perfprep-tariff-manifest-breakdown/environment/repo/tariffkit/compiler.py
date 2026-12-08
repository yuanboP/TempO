"""Turns a published rate card into the ladder the pricing modules read."""

from dataclasses import dataclass, replace

from .tables import ACCESSORIALS, LADDER_CEILING_KG, basis


class UnknownAccessorial(KeyError):
    """Raised when a movement carries a code no tariff publishes."""


@dataclass(frozen=True)
class CompiledTariff:
    card_code: str
    ladder: dict
    accessorials: tuple
    uplift_bps: int
    flat_cents: int

    def with_accessorials(self, codes):
        """Return this tariff with ``codes`` standing in for its own."""
        codes = tuple(codes)
        uplift, flat = surcharge_for(codes)
        return replace(
            self, accessorials=codes, uplift_bps=uplift, flat_cents=flat
        )

    def zones(self):
        return tuple(sorted(self.ladder))


def surcharge_for(codes):
    """Total the uplift and flat charge carried by ``codes``."""
    uplift = 0
    flat = 0
    for code in codes:
        entry = ACCESSORIALS.get(code)
        if entry is None:
            raise UnknownAccessorial(code)
        uplift += entry[0]
        flat += entry[1]
    return uplift, flat


def compile_card(card):
    """Expand ``card`` into a per-zone cumulative ladder."""
    bands = sorted(card.bands, key=lambda band: band.max_kg)
    if not bands:
        raise ValueError("rate card %r publishes no bands" % (card.code,))
    ladder = {}
    for zone, zone_bps in sorted(card.zone_uplift.items()):
        rung = [0]
        running = 0
        for kg in range(1, LADDER_CEILING_KG + 1):
            rate = bands[-1].cents_per_kg
            for band in bands:
                if kg <= band.max_kg:
                    rate = band.cents_per_kg
                    break
            running += rate + basis(rate, zone_bps)
            rung.append(running)
        ladder[zone] = tuple(rung)
    uplift, flat = surcharge_for(tuple(card.accessorials))
    return CompiledTariff(
        card.code, ladder, tuple(card.accessorials), uplift, flat
    )


def price_line(tariff, zone, billable_kg):
    """Return ``(base_cents, surcharge_cents)`` for one movement."""
    rung = tariff.ladder.get(zone)
    if rung is None:
        raise KeyError("zone %r is not on card %r" % (zone, tariff.card_code))
    kg = int(billable_kg)
    if kg < 0:
        kg = 0
    elif kg > len(rung) - 1:
        kg = len(rung) - 1
    base = rung[kg]
    return base, basis(base, tariff.uplift_bps) + tariff.flat_cents
