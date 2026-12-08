"""Yard dispatch wrappers around an already-opened shift."""

from inletvac.shift import OpsShift


def open_shift(operator, truck, tank_litres=2500):
    return OpsShift(operator=operator, truck=truck, tank_litres=tank_litres)


def run_pair_job(shift, left, right):
    return shift.clean_pair(left, right)


def reclean_grate(shift, inlet):
    return shift.reclean(inlet)


def stamp_matches(record, shift):
    return record.operator == shift.operator and record.truck == shift.truck
