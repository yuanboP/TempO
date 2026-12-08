#!/usr/bin/env python3
"""Grade a patch for report.pull_route."""

import sys
import traceback


def functional_gate():
    from inletvac.report import by_ward, pull_route, route_total
    from inletvac.roster import Catalog
    from inletvac.shift import OpsShift

    catalog = Catalog.sample()

    if pull_route([], "R. Hale", "V-14") != []:
        raise AssertionError("empty route must return an empty list")

    inlets = catalog.by_ward("north")
    if len(inlets) < 3:
        raise AssertionError("sample north ward is too small")
    recs = pull_route(inlets, "R. Hale", "V-14", tank_litres=2500)
    if len(recs) != len(inlets):
        raise AssertionError("one record per inlet")
    if [r.asset_id for r in recs] != [i.asset_id for i in inlets]:
        raise AssertionError("order must follow the inlet list")
    for inlet, rec in zip(inlets, recs):
        if rec.asset_id != inlet.asset_id:
            raise AssertionError("asset_id mismatch")
        if rec.operator != "R. Hale":
            raise AssertionError("operator stamp missing")
        if rec.truck != "V-14":
            raise AssertionError("truck stamp missing")
        if rec.debris_kg < 0:
            raise AssertionError("debris cannot be negative")
        if rec.vacuum_kpa <= 0:
            raise AssertionError("vacuum was not established")

    shift = OpsShift(operator="R. Hale", truck="V-14", tank_litres=2500)
    via_one = shift.clean_one(inlets[0])
    if recs[0].debris_kg != via_one.debris_kg:
        raise AssertionError("debris_kg must match a shift ticket")
    if recs[0].vacuum_kpa != via_one.vacuum_kpa:
        raise AssertionError("vacuum_kpa must match a shift ticket")

    south = catalog.by_ward("south")
    recs2 = pull_route(south, "R. Hale", "V-14")
    if len(recs2) != len(south):
        raise AssertionError("south route length")
    if route_total(recs2) != sum(r.debris_kg for r in recs2):
        raise AssertionError("rows must total")
    grouped = by_ward(recs2, catalog)
    if set(grouped) != {"south"}:
        raise AssertionError("rows must group by ward")

    rec = shift.clean_one(inlets[1])
    if rec.asset_id != inlets[1].asset_id:
        raise AssertionError("clean_one broken")
    pair = shift.clean_pair(inlets[0], inlets[1])
    if len(pair) != 2:
        raise AssertionError("clean_pair broken")

    east = catalog.by_ward("east")[:4]
    recs3 = pull_route(east, "K. Cho", "V-3", tank_litres=1800)
    if any(r.operator != "K. Cho" or r.truck != "V-3" for r in recs3):
        raise AssertionError("stamps must come from the arguments")
    other = OpsShift(operator="K. Cho", truck="V-3", tank_litres=1800)
    if recs3[0].vacuum_kpa != other.clean_one(east[0]).vacuum_kpa:
        raise AssertionError("tank_litres must affect vacuum")
    if recs3[0].debris_kg != other.clean_one(east[0]).debris_kg:
        raise AssertionError("debris must match the other tank's draw")


def count_workload():
    import inletvac.circuit as circuit

    n = [0]
    orig = circuit.spin_pto

    def wrapped(*a, **k):
        n[0] += 1
        return orig(*a, **k)

    circuit.spin_pto = wrapped

    from inletvac.report import pull_route
    from inletvac.roster import Catalog

    catalog = Catalog.sample()
    route = (
        catalog.by_ward("north")
        + catalog.by_ward("south")
        + catalog.by_ward("east")
    )[:20]

    recs = pull_route(route, "R. Hale", "V-14", tank_litres=2500)
    if len(recs) != 20:
        raise AssertionError("workload must return 20 records")
    if [r.asset_id for r in recs] != [i.asset_id for i in route]:
        raise AssertionError("workload order")
    return n[0]


def main():
    try:
        functional_gate()
    except Exception:
        traceback.print_exc()
        print("FAIL(correctness)")
        return 0

    try:
        observed = count_workload()
    except Exception:
        traceback.print_exc()
        print("FAIL(correctness)")
        return 0

    threshold = 3
    print(f"observed={observed} threshold={threshold}")
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
