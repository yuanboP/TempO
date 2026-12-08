from __future__ import annotations

import sys


def _fail_correctness() -> None:
    print("FAIL(correctness)")
    sys.exit(0)


def _functional_gate() -> None:
    try:
        from millinery.atelier import (
            block_crown,
            catalogue,
            pin_veil_guide,
            set_brim,
        )
        from millinery.styles import STYLES
    except Exception:
        _fail_correctness()

    try:
        g = pin_veil_guide("mourning", 56)
        if getattr(g, "style", None) != "mourning":
            raise AssertionError
        if getattr(g, "size_cm", None) != 56:
            raise AssertionError
        pins = list(g.pins)
        if len(pins) != 8:
            raise AssertionError
        if [p[0] for p in pins] != [i * 45.0 for i in range(8)]:
            raise AssertionError
        if any(p[1] != 12.5 for p in pins):
            raise AssertionError

        garden = pin_veil_guide("garden", 58)
        if len(garden.pins) != 6:
            raise AssertionError
        if garden.pins[0] != (0.0, 9.0):
            raise AssertionError
        if garden.pins[1][0] != 60.0:
            raise AssertionError

        riding = pin_veil_guide("riding", 54)
        if len(riding.pins) != 10:
            raise AssertionError
        if riding.pins[1][0] != 36.0:
            raise AssertionError
        if riding.pins[0][1] != 12.0:
            raise AssertionError

        snapshot = list(g.pins)
        crown = block_crown("mourning", 56)
        if list(g.pins) != snapshot:
            raise AssertionError
        if list(crown.stray_pins):
            raise AssertionError

        brim = set_brim("garden", 58)
        if list(brim.stray_pins):
            raise AssertionError

        if set(catalogue()) != set(STYLES):
            raise AssertionError

        try:
            pin_veil_guide("cloche", 56)
        except ValueError:
            pass
        else:
            raise AssertionError

        try:
            pin_veil_guide("mourning", 10)
        except ValueError:
            pass
        else:
            raise AssertionError
    except Exception:
        _fail_correctness()


def _patch_turn_last():
    import millinery.blocks as blocks

    orig = blocks.turn_last
    observed = {"n": 0}

    def counted(size_cm):
        observed["n"] += 1
        return orig(size_cm)

    for name, mod in list(sys.modules.items()):
        if mod is None:
            continue
        mod_name = getattr(mod, "__name__", "") or name
        if not str(mod_name).startswith("millinery"):
            continue
        try:
            attrs = dir(mod)
        except Exception:
            continue
        for attr in attrs:
            try:
                if getattr(mod, attr, None) is orig:
                    setattr(mod, attr, counted)
            except Exception:
                pass
    return observed


def main() -> None:
    sys.path.insert(0, ".")
    _functional_gate()

    from millinery.atelier import pin_veil_guide
    from millinery import blocks

    blocks.finishing_stand.clear()
    observed = _patch_turn_last()

    for _ in range(20):
        pin_veil_guide("mourning", 61)

    count = observed["n"]
    threshold = 4
    print("observed=%d threshold=%d" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
