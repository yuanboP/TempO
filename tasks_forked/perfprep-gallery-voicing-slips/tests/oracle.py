import os
import sys
import traceback

sys.path.insert(0, os.getcwd())


def fail_correctness(detail=""):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    sys.exit(0)


def patch_speech(hook, original):
    for name, mod in list(sys.modules.items()):
        if not name or not name.startswith("organloft") or mod is None:
            continue
        if getattr(mod, "speech_pipe", None) is original:
            setattr(mod, "speech_pipe", hook)


def check_slips(loft, slips):
    from organloft.speech import rank_load
    from organloft.walk import walk_enclosures

    expected = [(unit.name, rank_load(unit)) for unit in walk_enclosures(loft)]
    if not isinstance(slips, list):
        fail_correctness("voicing_slips must return a list")
    if len(slips) != len(expected):
        fail_correctness(f"expected {len(expected)} slips, got {len(slips)}")
    for got, want in zip(slips, expected):
        if not isinstance(got, tuple) or len(got) != 2:
            fail_correctness("each slip must be a (name, load) pair")
        name, load = got
        if name != want[0]:
            fail_correctness(f"order/name mismatch: {name!r} vs {want[0]!r}")
        try:
            load = float(load)
        except (TypeError, ValueError):
            fail_correctness("load is not a number")
        if abs(load - want[1]) > 1e-8:
            fail_correctness(f"load mismatch for {name}")


def main():
    try:
        from organloft.catalog import chapel_loft
        from organloft.slips import voicing_slips
    except Exception:
        traceback.print_exc()
        fail_correctness("import failed")

    try:
        check_slips(chapel_loft(), voicing_slips(chapel_loft()))
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("functional check raised")

    import organloft.speech as speech
    from organloft.catalog import assemble

    original = speech.speech_pipe
    box = {"n": 0}

    def hooked(pipe):
        box["n"] += 1
        return original(pipe)

    speech.speech_pipe = hooked
    patch_speech(hooked, original)

    if hasattr(speech, "_voiced"):
        speech._voiced.clear()

    loft = assemble(
        "yard",
        galleries=2,
        divisions=2,
        chests=2,
        stops=2,
        ranks=2,
        pipes=8,
    )
    try:
        slips = voicing_slips(loft)
    except Exception:
        traceback.print_exc()
        fail_correctness("workload raised")

    observed = box["n"]
    try:
        check_slips(loft, slips)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("workload check raised")

    threshold = 640
    print(f"observed={observed} threshold={threshold}")
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
