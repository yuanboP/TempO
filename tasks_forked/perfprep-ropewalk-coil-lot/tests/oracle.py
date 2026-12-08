"""Grade a lay_lot patch. Functional gate first, then compile_lay count."""

from __future__ import annotations

import sys
import traceback


def _fail_correctness(detail: str = "") -> None:
    if detail:
        print(detail)
    print("FAIL(correctness)")
    raise SystemExit(0)


def _spec_and_coils(prefix: str, n: int, strands: int, tpm: float):
    from ropewalk.coils import Coil
    from ropewalk.garnish import Garnish
    from ropewalk.specs import LaySpec
    from ropewalk.yarns import catalogue

    spec = LaySpec(
        catalogue("manila"),
        strands=strands,
        twist_dir="Z",
        twist_per_metre=tpm,
        garnish=(Garnish("worming", 0.35), Garnish("serving", 0.8)),
    )
    coils = [
        Coil(tag=f"{prefix}{i:03d}", length_m=7.5 + i * 0.75, core_id=f"core-{i}")
        for i in range(n)
    ]
    return spec, coils


def main() -> None:
    try:
        from ropewalk.specs import StruckCoil
        from ropewalk.walk import lay_lot, run_walk
    except Exception as exc:
        _fail_correctness(f"import failed: {exc!r}")

    spec, coils = _spec_and_coils("G", 6, strands=3, tpm=38.0)
    try:
        got = lay_lot(spec, coils)
        expected = [run_walk(spec, coil) for coil in coils]
        empty = lay_lot(spec, [])
    except Exception:
        traceback.print_exc()
        _fail_correctness("lay_lot raised")

    if empty != []:
        _fail_correctness("empty lot must be []")
    if not isinstance(got, list) or len(got) != len(coils):
        _fail_correctness("lay_lot must return one result per coil")
    if got != expected:
        _fail_correctness("lay_lot must match run_walk per coil")
    if not all(isinstance(item, StruckCoil) for item in got):
        _fail_correctness("results must be StruckCoil values")

    import ropewalk.lay as lay_mod

    real = lay_mod.compile_lay
    box = {"n": 0}

    def wrapped(spec, *args, **kwargs):
        box["n"] += 1
        return real(spec, *args, **kwargs)

    lay_mod.compile_lay = wrapped

    work_spec, work_coils = _spec_and_coils("W", 24, strands=4, tpm=33.0)
    try:
        out = lay_lot(work_spec, work_coils)
    except Exception:
        traceback.print_exc()
        _fail_correctness("workload raised")

    if not isinstance(out, list) or len(out) != 24:
        _fail_correctness("workload must return 24 struck coils")

    observed = box["n"]
    threshold = 4
    print(f"observed={observed} threshold={threshold}")
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
