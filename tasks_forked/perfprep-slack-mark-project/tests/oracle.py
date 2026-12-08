#!/usr/bin/env python3
"""Grade a patch that adds tidegate.slack.project_card."""

from __future__ import annotations

import sys
import traceback


def fail_correctness(reason: str) -> None:
    print(f"correctness error: {reason}")
    print("FAIL(correctness)")
    raise SystemExit(0)


def functional_gate() -> None:
    try:
        from tidegate.slack import TideCard, Slack, card_from_rows, project_card
        from tidegate.stock import west_marsh, pocket_creek, east_spit
    except Exception as exc:
        fail_correctness(f"import failed: {exc}")

    yard = west_marsh()
    card = card_from_rows([
        {"S00": 2, "p1": 1},
        {"S02": 4, "p3": 7},
        {"S04": 1},
    ])
    try:
        got = project_card(yard, card)
    except Exception as exc:
        fail_correctness(f"project_card raised: {exc}")

    if not isinstance(got, list):
        fail_correctness(f"expected a list, got {type(got)!r}")
    if len(got) != 3:
        fail_correctness(f"expected 3 slacks, got {len(got)}")

    expected = [
        {"north-barrel": 1},
        {"mid-barrel": 7},
        {"south-barrel": 1},
    ]
    # S00 and p1 both sit on north-barrel; later mark (p1) wins -> 1
    # S02 and p3 both sit on mid-barrel; later mark (p3) wins -> 7
    if got != expected:
        fail_correctness(f"projection mismatch: {got!r} != {expected!r}")

    mixed = card_from_rows([{"S05": 9, "p4": 3}])
    got_mixed = project_card(yard, mixed)
    if got_mixed != [{"south-barrel": 3}]:
        fail_correctness(f"later-mark rule failed: {got_mixed!r}")

    split = card_from_rows([{"S00": 2, "S04": 5}])
    got_split = project_card(yard, split)
    if got_split != [{"north-barrel": 2, "south-barrel": 5}]:
        fail_correctness(f"split culverts failed: {got_split!r}")

    empty = project_card(yard, TideCard([]))
    if empty != []:
        fail_correctness(f"empty card should be []: {empty!r}")

    blank_slack = project_card(yard, TideCard([Slack({})]))
    if blank_slack != [{}]:
        fail_correctness(f"blank slack should be {{}}: {blank_slack!r}")

    try:
        project_card(yard, card_from_rows([{"nope": 1}]))
    except KeyError:
        pass
    else:
        fail_correctness("unknown mark should raise KeyError")

    spit = east_spit()
    spit_card = card_from_rows([{"EA": 1, "e4": 2}, {"ED": 8}])
    spit_got = project_card(spit, spit_card)
    if spit_got != [{"flood-gate": 1, "ebb-gate": 2}, {"ebb-gate": 8}]:
        fail_correctness(f"east_spit projection failed: {spit_got!r}")

    creek = pocket_creek()
    creek_got = project_card(creek, card_from_rows([{"PK": 4}, {"k0": 1}]))
    if creek_got != [{"lone-barrel": 4}, {"lone-barrel": 1}]:
        fail_correctness(f"pocket_creek projection failed: {creek_got!r}")


def instrument_list_paddles():
    import tidegate.paddles as paddles_mod

    real = paddles_mod.list_paddles
    hits = {"n": 0}

    def wrapped(*args, **kwargs):
        hits["n"] += 1
        return real(*args, **kwargs)

    paddles_mod.list_paddles = wrapped
    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        try:
            bound = getattr(mod, "list_paddles", None)
        except Exception:
            continue
        if bound is real:
            setattr(mod, "list_paddles", wrapped)
    return hits


def make_workload():
    from tidegate.slack import card_from_rows
    from tidegate.stock import stretch_yard

    yard = stretch_yard(8, 4)
    n_paddles = 32
    slacks = []
    for i in range(24):
        row = {}
        for k in range(6):
            idx = (i * 3 + k) % n_paddles
            mark = f"S{idx:02d}" if (i + k) % 2 == 0 else f"p{idx}"
            row[mark] = (i + k) % 9
        slacks.append(row)
    return yard, card_from_rows(slacks)


def main() -> None:
    try:
        functional_gate()
        yard, card = make_workload()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        print("FAIL(correctness)")
        raise SystemExit(0)

    hits = instrument_list_paddles()
    try:
        from tidegate.slack import project_card
        result = project_card(yard, card)
    except Exception:
        traceback.print_exc()
        print("FAIL(correctness)")
        raise SystemExit(0)

    if not isinstance(result, list) or len(result) != 24:
        print("workload returned a malformed projection")
        print("FAIL(correctness)")
        raise SystemExit(0)

    observed = hits["n"]
    threshold = 8
    print(f"observed={observed} threshold={threshold}")
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
