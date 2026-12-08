"""Builders for retort charges used by the package tests."""

from gasworks.charge import Bed, Charge, CoalLot, DrawSlip, RetortFace


def make_charge(
    seam="NineFoot",
    heat=12,
    mouth=3,
    bench="B",
    mesh=16,
    slack=0.12,
    slack_bits=None,
    hour=4,
    color="cherry",
    clinker=2,
    beds=None,
):
    if slack_bits is None:
        slack_bits = ["fines", "nut"]
    if beds is None:
        beds = [Bed("oxide-1", "lime", 8), Bed("oxide-2", "iron", 6)]
    return Charge(
        RetortFace(bench, mouth, heat),
        CoalLot(seam, mesh, slack, slack_bits),
        DrawSlip(hour, color, clinker),
        beds,
    )
