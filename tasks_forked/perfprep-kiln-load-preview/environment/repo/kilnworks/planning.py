"""Turning a piece and a chamber into a firing plan."""

from dataclasses import dataclass

from . import kilns, thermal, wares


@dataclass(frozen=True)
class FiringPlan:
    """What the chamber will do for one piece."""

    tag: str
    peak_c: int
    soak_minutes: int
    ramp_c_per_hour: float
    risk: str


@dataclass(frozen=True)
class FiringSchedule:
    """A whole firing, top to bottom."""

    kiln_id: str
    plans: tuple
    peak_c: int
    total_minutes: int


def plan_with_model(model, atmosphere, ware):
    """Plan one piece against an already settled chamber model."""
    wanted = wares.maturity_c(ware)
    peak = min(wanted, model.ceiling_c)
    rate = thermal.rate_at(model, peak)
    ramp = round(rate * (1.0 - min(ware.thickness_mm, 20.0) / 50.0), 2)
    if atmosphere.reduction:
        ramp = round(ramp * 0.85, 2)
    soak = wares.soak_floor(ware) + model.lag_minutes
    if atmosphere.exchange_per_hour > 4.0:
        soak += 10
    if peak < wanted:
        risk = "underfired"
    elif ware.thickness_mm >= 14.0 and ramp > 90.0:
        risk = "shock"
    elif ware.mass_g > 3000 and soak < 45:
        risk = "cold-core"
    else:
        risk = "ok"
    return FiringPlan(ware.tag, peak, soak, ramp, risk)


def plan_ware(kiln, ware):
    """Plan one piece for a chamber."""
    return plan_with_model(thermal.build_kiln_model(kiln), kilns.atmosphere_for(kiln), ware)


def schedule_firing(kiln, ware_list):
    """Build the schedule for everything going in together."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    plans = tuple(plan_with_model(model, atmosphere, w) for w in ware_list)
    peak = max((p.peak_c for p in plans), default=0)
    climb = int(peak / max(min((p.ramp_c_per_hour for p in plans), default=1.0), 1.0) * 60)
    total = climb + max((p.soak_minutes for p in plans), default=0) + model.lag_minutes
    return FiringSchedule(kiln.kiln_id, plans, peak, total)


def simulate_cooldown(kiln, ware_list):
    """Minutes from peak back down to handling temperature for each piece."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    out = []
    for ware in ware_list:
        plan = plan_with_model(model, atmosphere, ware)
        drop = thermal.rate_at(model, plan.peak_c) * 0.4
        out.append((ware.tag, int((plan.peak_c - 60) / max(drop, 1.0) * 60) + model.lag_minutes))
    return tuple(out)


def hottest_band(kiln, ware_list):
    """The working band the firing tops out in."""
    model = thermal.build_kiln_model(kiln)
    atmosphere = kilns.atmosphere_for(kiln)
    peak = max((plan_with_model(model, atmosphere, w).peak_c for w in ware_list), default=0)
    return thermal.band_of(peak)
