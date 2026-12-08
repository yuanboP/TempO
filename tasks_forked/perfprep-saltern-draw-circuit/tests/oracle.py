import sys
import traceback

THRESHOLD = 4
WORKLOAD = 24


def fail_correctness(message=None):
    if message:
        print(message)
    print("FAIL(correctness)")
    sys.exit(0)


def sample_spec(**overrides):
    from saltern.brine import BrineSpec

    fields = dict(
        variety="solar",
        intake_baume=8.0,
        target_baume=29.5,
        gypsum_cut=14.0,
        bittern_cut=26.0,
        wind_factor=1.0,
        sky="haze",
    )
    fields.update(overrides)
    return BrineSpec(**fields)


def sample_pond(name, **overrides):
    from saltern.ponds import Pond

    fields = dict(
        name=name,
        area_m2=1200.0,
        depth_cm=18.0,
        charge_m3=210.0,
        starting_baume=8.0,
        algae=False,
    )
    fields.update(overrides)
    return Pond(**fields)


def functional_gate():
    try:
        from saltern.desk import draw_circuit, draw_pond
        from saltern.ponds import Pond
    except Exception:
        traceback.print_exc()
        fail_correctness()

    spec = sample_spec()
    ponds = [
        sample_pond("n1"),
        sample_pond("n2", area_m2=900.0, charge_m3=150.0, depth_cm=22.0),
        sample_pond("n3", algae=True, starting_baume=7.4),
        sample_pond("n4", starting_baume=11.5, charge_m3=260.0),
    ]
    original = [Pond(**p.__dict__) for p in ponds]

    try:
        empty = draw_circuit(spec, [])
        if empty != []:
            fail_correctness("empty circuit must return []")
        got = draw_circuit(spec, ponds)
        if not isinstance(got, list):
            fail_correctness("draw_circuit must return a list")
        if len(got) != len(ponds):
            fail_correctness("one ticket per pond")
        expected = [draw_pond(spec, pond) for pond in ponds]
        if got != expected:
            fail_correctness("tickets must match a single-pond draw")
        if ponds != original:
            fail_correctness("ponds must not be mutated")
        names = [ticket.pond_name for ticket in got]
        if names != [p.name for p in ponds]:
            fail_correctness("ticket order must follow the circuit")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness()


def count_binds():
    import saltern.cascade as cascade_mod
    import saltern.desk as desk_mod
    import saltern.harvest as harvest_mod
    import saltern.house as house_mod
    from saltern.desk import draw_circuit

    original = cascade_mod.bind_cascade
    observed = [0]

    def wrapped(*args, **kwargs):
        observed[0] += 1
        return original(*args, **kwargs)

    cascade_mod.bind_cascade = wrapped
    for module in (desk_mod, harvest_mod, house_mod):
        if getattr(module, "bind_cascade", None) is original:
            module.bind_cascade = wrapped

    spec = sample_spec(variety="well", intake_baume=9.0, gypsum_cut=15.0)
    ponds = []
    for i in range(WORKLOAD):
        ponds.append(
            sample_pond(
                "w%02d" % i,
                area_m2=800.0 + i * 15,
                charge_m3=160.0 + i * 3,
                depth_cm=16.0 + (i % 5),
                starting_baume=8.5 + (i % 3) * 0.2,
                algae=(i % 7 == 0),
            )
        )
    try:
        tickets = draw_circuit(spec, ponds)
        if len(tickets) != WORKLOAD:
            fail_correctness("workload must return one ticket per pond")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness()
    return observed[0]


def main():
    functional_gate()
    count = count_binds()
    print("observed=%d threshold=%d" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
