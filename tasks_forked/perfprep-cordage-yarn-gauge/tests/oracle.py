import sys
import traceback


def _emit_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _functional_gate():
    try:
        from cordage.exceptions import InvalidSample, UnknownAlley
        from cordage.heckle import lot_from_heckle
        from cordage.proof import gauge_yarn
        from cordage.types import YarnGauge, YarnSample
        from cordage.walk import sample_walk
    except Exception:
        traceback.print_exc(file=sys.stderr)
        _emit_correctness()

    walk = sample_walk()
    sample = YarnSample("lotA-00", 4.0, "hemp")
    try:
        reading = gauge_yarn(walk, "north-alley", sample)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        _emit_correctness()

    if not isinstance(reading, YarnGauge):
        _emit_correctness()
    if reading.tag != "lotA-00" or reading.diameter_mm != 4.0:
        _emit_correctness()
    if reading.twist_residual != 3.8:
        _emit_correctness()
    if not isinstance(reading.jenny_serial, str) or not reading.jenny_serial:
        _emit_correctness()

    south = gauge_yarn(walk, "south-alley", YarnSample("s", 4.0, "hemp"))
    if south.twist_residual != 2.6:
        _emit_correctness()

    manila = gauge_yarn(walk, "hemp-walk", YarnSample("m", 5.0, "manila"))
    # 60/10 - 5.0 * 0.22 = 4.9
    if manila.twist_residual != 4.9:
        _emit_correctness()

    lot = lot_from_heckle("gate", [3.0, 3.5, 4.0], fibre="sisal")
    for item in lot:
        got = gauge_yarn(walk, "wire-side", item)
        if got.tag != item.tag or got.diameter_mm != item.diameter_mm:
            _emit_correctness()

    try:
        gauge_yarn(walk, "ghost-walk", sample)
    except UnknownAlley:
        pass
    except Exception:
        _emit_correctness()
    else:
        _emit_correctness()

    try:
        gauge_yarn(walk, "north-alley", YarnSample("bad", 0.0, "hemp"))
    except InvalidSample:
        pass
    except Exception:
        _emit_correctness()
    else:
        _emit_correctness()

    try:
        gauge_yarn(walk, "north-alley", YarnSample("neg", -1.5, "hemp"))
    except InvalidSample:
        pass
    except Exception:
        _emit_correctness()
    else:
        _emit_correctness()


def _patch_align():
    import cordage.jennies as jennies

    original = jennies.align_jenny
    observed = {"n": 0}

    def wrapped(*args, **kwargs):
        observed["n"] += 1
        return original(*args, **kwargs)

    for module in list(sys.modules.values()):
        try:
            if getattr(module, "align_jenny", None) is original:
                setattr(module, "align_jenny", wrapped)
        except Exception:
            pass
    jennies.align_jenny = wrapped
    return observed


def _workload(observed):
    from cordage.heckle import lot_from_heckle
    from cordage.proof import gauge_yarn
    from cordage.walk import sample_walk

    walk = sample_walk()
    lot = lot_from_heckle("bench", [2.5 + 0.1 * i for i in range(20)], fibre="hemp")
    for sample in lot:
        gauge_yarn(walk, "north-alley", sample)
    return observed["n"]


def main():
    _functional_gate()
    observed = _patch_align()
    try:
        count = _workload(observed)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        _emit_correctness()
    threshold = 3
    print("observed %d" % count)
    print("threshold %d" % threshold)
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
