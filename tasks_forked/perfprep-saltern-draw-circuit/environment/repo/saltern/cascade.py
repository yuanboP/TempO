"""Bind a cascade plan from a brine spec, then apply it to ponds."""

from dataclasses import dataclass

from saltern import brine, weather
from saltern.tickets import HarvestTicket

STAGE_NAMES = ("pickle", "lime", "gypsum", "make", "crystallizer")


@dataclass(frozen=True)
class CascadeStage:
    name: str
    enter_baume: float
    leave_baume: float
    residence_h: float
    weir_mm: float
    evaporate_mm: float


@dataclass
class CascadePlan:
    spec: object
    stages: list
    harvest_baume: float
    rake_passes: int
    recovery: float
    bittern_frac: float
    density_k: float

    def within_band(self, pond):
        lo = self.spec.intake_baume - 2.0
        hi = self.spec.intake_baume + 2.0
        return lo <= pond.starting_baume <= hi

    def preview(self, pond):
        hours = _hours_for(self, pond)
        kg = _harvest_kg(self, pond)
        return {"hours": hours, "harvested_kg": kg, "in_band": self.within_band(pond)}

    def apply(self, pond):
        hours = _hours_for(self, pond)
        kg = _harvest_kg(self, pond)
        bittern = round(pond.charge_m3 * self.bittern_frac, 3)
        if pond.algae:
            grade = "washed"
        elif not self.within_band(pond):
            grade = "off-band"
        elif pond.starting_baume >= self.spec.gypsum_cut:
            grade = "coarse"
        else:
            grade = "fine"
        return HarvestTicket(
            pond_name=pond.name,
            harvested_kg=kg,
            final_baume=round(self.harvest_baume, 3),
            hours=hours,
            rake_passes=self.rake_passes,
            bittern_m3=bittern,
            grade=grade,
            stages_run=len(self.stages),
        )


def bind_cascade(spec):
    row = brine.variety_row(spec.variety)
    sky_k = brine.sky_row(spec.sky)
    if spec.intake_baume < row["min_intake"] or spec.intake_baume > row["max_intake"]:
        raise ValueError(
            "intake Baumé %.2f outside %s band [%.1f, %.1f]"
            % (spec.intake_baume, spec.variety, row["min_intake"], row["max_intake"])
        )
    if spec.target_baume <= spec.intake_baume:
        raise ValueError("target Baumé must sit above intake")
    evap = weather.settle_evaporation(spec.wind_factor, sky_k, row["evap_k"])
    cuts = _stage_cuts(spec)
    stages = []
    enter = spec.intake_baume
    for name, leave in zip(STAGE_NAMES, cuts):
        span = max(leave - enter, 0.05)
        residence = round((span / max(evap, 0.05)) * 6.0 + _depth_bias(name), 3)
        weir = round(18.0 + span * 4.5 + evap * 1.1, 2)
        stages.append(
            CascadeStage(
                name=name,
                enter_baume=round(enter, 3),
                leave_baume=round(leave, 3),
                residence_h=residence,
                weir_mm=weir,
                evaporate_mm=round(evap * span, 3),
            )
        )
        enter = leave
    rake = row["rake_base"] + (1 if spec.sky == "overcast" else 0)
    if spec.wind_factor < 0.7:
        rake += 1
    return CascadePlan(
        spec=spec,
        stages=stages,
        harvest_baume=spec.target_baume,
        rake_passes=rake,
        recovery=row["recovery"],
        bittern_frac=row["bittern_frac"],
        density_k=row["density_k"],
    )


def _stage_cuts(spec):
    start = spec.intake_baume
    gypsum = spec.gypsum_cut
    bittern = spec.bittern_cut
    target = spec.target_baume
    lime = start + (gypsum - start) * 0.45
    make = gypsum + (bittern - gypsum) * 0.55
    return (lime, gypsum, make, bittern, target)


def _depth_bias(name):
    return {
        "pickle": 1.2,
        "lime": 0.8,
        "gypsum": 1.0,
        "make": 1.4,
        "crystallizer": 2.1,
    }[name]


def _hours_for(plan, pond):
    body = sum(stage.residence_h for stage in plan.stages)
    depth_k = 0.85 + (pond.depth_cm / 40.0) * 0.30
    area_k = 0.95 + min(pond.area_m2, 4000.0) / 20000.0
    return round(body * depth_k * area_k, 3)


def _harvest_kg(plan, pond):
    mass = pond.charge_m3 * plan.density_k * 1000.0 * plan.recovery
    if pond.algae:
        mass *= 0.92
    if not plan.within_band(pond):
        mass *= 0.88
    return round(mass, 2)
