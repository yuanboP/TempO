"""Paperwork the yard hands over with a shipment."""

from .alloys import compositions_for, dominant_element, trace_excess
from .heats import ingot_profile
from .tolerances import limits_for


def out_of_tolerance(bench, heat):
    limits = limits_for(heat.grade)
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    flagged = []
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        if trace_excess(composition, limits):
            flagged.append(ingot.tag)
    return flagged


def mould_dominants(bench, heat):
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    dominants = {}
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        dominants[ingot.mould] = dominant_element(composition)
    return dominants


def shipment_tally(bench, heat):
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    tally = {}
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        element = dominant_element(composition)
        tally[element] = tally.get(element, 0) + 1
    return tally


def reject_slip(bench, heat, ingot):
    profile = ingot_profile(bench, ingot, limits_for(heat.grade))
    if profile is None or not profile.flagged:
        return None
    return "{0}/{1} rejected: {2}".format(
        heat.number, profile.tag, ",".join(profile.flagged)
    )
