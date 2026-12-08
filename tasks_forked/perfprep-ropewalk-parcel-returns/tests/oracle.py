import sys


def _fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _same_fields(yarn, ticket, canvas, lay):
    return (
        ticket.tag == yarn.tag
        and ticket.fibre == yarn.fibre
        and ticket.wrap == canvas
        and ticket.lay == lay
        and bool(ticket.hawser_id)
    )


def functional_gate():
    try:
        from hawser.canvas import check_grade
        from hawser.desk import proof_sample, splice_remnants, take_in_coil
        from hawser.returns import ReturnBin, parcel_returns
        from hawser.single import parcel_one
        from hawser.types import Yarn
    except Exception:
        return False

    try:
        if parcel_returns([], "no.4-tarred") != []:
            return False

        yarns = [
            Yarn(tag="G%03d" % i, fibre="hemp", denier=120 + i) for i in range(6)
        ]
        out = parcel_returns(yarns, "no.4-tarred", lay="right")
        if len(out) != 6:
            return False
        if any(not _same_fields(y, t, "no.4-tarred", "right") for y, t in zip(yarns, out)):
            return False
        if any(y.wrap is not None for y in yarns):
            return False

        left = parcel_returns(yarns[:2], "duck-12", lay="left")
        if any(not _same_fields(y, t, "duck-12", "left") for y, t in zip(yarns[:2], left)):
            return False

        mixed = [
            Yarn("mx-a", "sisal", 80),
            Yarn("mx-b", "coir", 90),
            Yarn("mx-c", "manila", 100),
        ]
        mixed_out = parcel_returns(mixed, "no.2-plain")
        if any(
            not _same_fields(y, t, "no.2-plain", "right")
            for y, t in zip(mixed, mixed_out)
        ):
            return False

        one = Yarn("agree-1", "cotton", 70)
        via_list = parcel_returns([one], "no.6-light", lay="cable")
        via_one = parcel_one(one, "no.6-light", lay="cable")
        if len(via_list) != 1:
            return False
        if (
            via_list[0].tag != via_one.tag
            or via_list[0].fibre != via_one.fibre
            or via_list[0].wrap != via_one.wrap
            or via_list[0].lay != via_one.lay
        ):
            return False

        try:
            parcel_returns([Yarn("bad-c", "hemp", 100)], "burlap")
            return False
        except ValueError:
            pass

        try:
            parcel_returns([Yarn("bad-l", "hemp", 100)], "no.4-tarred", lay="square")
            return False
        except ValueError:
            pass

        check_grade("no.4-tarred")
        coil = take_in_coil(
            [Yarn("desk-a", "hemp", 50), Yarn("desk-b", "hemp", 51)],
            lay="right",
        )
        if len(coil) != 2 or coil[0].hawser_id != coil[1].hawser_id:
            return False
        rem = splice_remnants([Yarn("desk-c", "sisal", 88)])
        if rem[0].lay != "left":
            return False
        proof = proof_sample(Yarn("desk-d", "coir", 95))
        if proof.tag != "desk-d":
            return False

        bin_ = ReturnBin()
        bin_.accept(Yarn("bin-1", "hemp", 100), "worn serving")
        if len(bin_.waiting()) != 1:
            return False
    except Exception:
        return False
    return True


def measure():
    import hawser.whirl as whirl
    from hawser.returns import parcel_returns
    from hawser.types import Yarn

    orig = whirl.engage
    seen = {"n": 0}

    def wrapped(payload):
        seen["n"] += 1
        return orig(payload)

    whirl.engage = wrapped
    for name, mod in list(sys.modules.items()):
        if name == "hawser.whirl" or not name.startswith("hawser"):
            continue
        if getattr(mod, "engage", None) is orig:
            setattr(mod, "engage", wrapped)

    yarns = [
        Yarn(tag="W%03d" % i, fibre="manila", denier=200 + i) for i in range(24)
    ]
    tickets = parcel_returns(yarns, "no.6-light", lay="cable")
    if len(tickets) != 24:
        return None
    if any(not _same_fields(y, t, "no.6-light", "cable") for y, t in zip(yarns, tickets)):
        return None
    return seen["n"]


def main():
    if not functional_gate():
        _fail_correctness()
    try:
        observed = measure()
    except Exception:
        _fail_correctness()
    if observed is None:
        _fail_correctness()
    threshold = 4
    print("observed=%s threshold=%s" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
