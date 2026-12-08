"""kilnworks -- firing schedules for a studio pottery kiln room."""

from .kilns import Kiln, Atmosphere, atmosphere_for
from .wares import Ware, maturity_c, soak_floor
from .thermal import KilnModel, build_kiln_model
from .planning import FiringPlan, plan_with_model, plan_ware, schedule_firing, simulate_cooldown
from .loads import LoadSummary, rack_utilisation, describe_load

__all__ = [
    "Kiln",
    "Atmosphere",
    "atmosphere_for",
    "Ware",
    "maturity_c",
    "soak_floor",
    "KilnModel",
    "build_kiln_model",
    "FiringPlan",
    "plan_with_model",
    "plan_ware",
    "schedule_firing",
    "simulate_cooldown",
    "LoadSummary",
    "rack_utilisation",
    "describe_load",
]
