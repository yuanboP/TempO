#!/usr/bin/env python3
"""Grade an ullage_slips patch: correctness first, then dip_seal count."""

import importlib
import sys
import traceback
import unittest


THRESHOLD = 3
WORKLOAD = 20


def fail_correctness(reason=None):
    if reason:
        sys.stderr.write(reason + "\n")
    print("FAIL(correctness)")
    sys.exit(0)


def load_excise():
    for name in list(sys.modules):
        if name == "excise" or name.startswith("excise."):
            del sys.modules[name]
    import excise.slips
    import excise.gauge
    import excise.vault
    import excise.fixtures
    importlib.reload(excise.gauge)
    importlib.reload(excise.vault)
    importlib.reload(excise.fixtures)
    importlib.reload(excise.slips)
    return excise.slips, excise.gauge, excise.vault, excise.fixtures


def run_existing_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    return result.wasSuccessful()


def check_behaviour(slips_mod, vault, fixtures):
    if not hasattr(slips_mod, "ullage_slips"):
        raise AssertionError("ullage_slips is missing")
    fn = slips_mod.ullage_slips
    casks = fixtures.make_casks(7, prefix="H")
    bond = vault.seal_bond("V-8", "2026-Q3", casks, officer="A. Wren")
    issued = fn(bond)
    if issued is None:
        raise AssertionError("ullage_slips returned None")
    issued = list(issued)
    if len(issued) != len(bond.casks):
        raise AssertionError("expected %d slips, got %d" % (len(bond.casks), len(issued)))
    for slip, cask in zip(issued, bond.casks):
        if slip.mark != cask.mark:
            raise AssertionError("mark mismatch")
        if slip.spirit != cask.spirit:
            raise AssertionError("spirit mismatch")
        if slip.litres != cask.litres:
            raise AssertionError("litres mismatch")
        if slip.dip != bond.dip:
            raise AssertionError("slip dip does not match the bond")
    other = vault.seal_bond(
        "V-8", "2026-Q4", fixtures.make_casks(7, prefix="J"), officer="A. Wren"
    )
    other_slips = list(fn(other))
    if other.dip == bond.dip:
        raise AssertionError("fixture bonds collided")
    if any(slip.dip != other.dip for slip in other_slips):
        raise AssertionError("second bond slips carry the wrong dip")
    if other_slips[0].dip == issued[0].dip:
        raise AssertionError("slips leaked a dip across bonds")
    yard = fixtures.make_casks(3, prefix="L")
    loose = slips_mod.slip_for_loose_cask(yard[0], yard)
    if loose.mark != yard[0].mark or loose.dip != __import__(
        "excise.gauge", fromlist=["dip_seal"]
    ).dip_seal(yard):
        raise AssertionError("slip_for_loose_cask was broken")


def install_counter(gauge_mod):
    orig = gauge_mod.dip_seal
    box = {"n": 0, "orig": orig}

    def wrapped(casks):
        box["n"] += 1
        return orig(casks)

    box["wrapped"] = wrapped
    for name, mod in list(sys.modules.items()):
        if mod is None:
            continue
        if name == "excise.gauge" or name.startswith("excise."):
            current = getattr(mod, "dip_seal", None)
            if current is orig or current is wrapped:
                setattr(mod, "dip_seal", wrapped)
    gauge_mod.dip_seal = wrapped
    return box


def main():
    if not run_existing_tests():
        fail_correctness("existing tests failed")
    try:
        slips_mod, gauge_mod, vault, fixtures = load_excise()
        check_behaviour(slips_mod, vault, fixtures)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        fail_correctness()

    slips_mod, gauge_mod, vault, fixtures = load_excise()
    if not hasattr(slips_mod, "ullage_slips"):
        fail_correctness("ullage_slips is missing")
    bond = vault.seal_bond(
        "V-W", "2026-Q1", fixtures.make_casks(WORKLOAD, prefix="W"), officer="K. Moss"
    )
    box = install_counter(gauge_mod)
    slips_mod.ullage_slips(bond)
    observed = box["n"]
    print("observed=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
