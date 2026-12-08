import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

THRESHOLD = 100

BEDS = [
    "nalder",
    "holt-end",
    "sallow-fen",
    "wytham",
    "cricklade",
    "radcot",
    "kelmscott",
    "leachlade",
]


def make(bed, stool, year=2022, length=120):
    from osiery.rods import Withy

    return Withy(bed, year, length, 12, "buff", str(stool))


def functional_gate():
    from osiery.tickets import collapse_tickets, same_flex

    if collapse_tickets([]) != []:
        return False

    a = make("nalder", 1)
    b = make("nalder", 2)
    out = collapse_tickets([a, b])
    if out != [a] or out[0] is not a:
        return False

    distinct = [make(bed, i) for i, bed in enumerate(BEDS)]
    out = collapse_tickets(distinct)
    if out != distinct:
        return False
    if any(left is not right for left, right in zip(out, distinct)):
        return False

    n1 = make("nalder", 1)
    w1 = make("wytham", 2)
    n2 = make("nalder", 3)
    w2 = make("wytham", 4)
    c1 = make("cricklade", 5)
    out = collapse_tickets([n1, w1, n2, w2, c1])
    if out != [n1, w1, c1]:
        return False
    if out[0] is not n1 or out[1] is not w1 or out[2] is not c1:
        return False

    n = make("nalder", 10)
    e = make("eyot-west", 11)
    if not same_flex(n, e):
        return False
    out = collapse_tickets([n, e])
    if out != [n] or out[0] is not n:
        return False

    out = collapse_tickets([e, n])
    if out != [e] or out[0] is not e:
        return False

    n = make("nalder", 20)
    w = make("wytham", 21)
    e = make("eyot-west", 22)
    if collapse_tickets([n, w, e]) != [n, w]:
        return False

    single = [make("sallow-fen", 1)]
    if collapse_tickets(single) != single:
        return False

    return True


def workload():
    rods = []
    for i, bed in enumerate(BEDS):
        rods.append(make(bed, f"u{i}"))
    for i in range(80):
        rods.append(make("nalder", f"d{i}", length=100 + i))
    return rods


def main():
    try:
        from osiery import tickets as _tickets

        getattr(_tickets, "collapse_tickets")
    except Exception:
        print("FAIL(correctness)")
        return 0

    try:
        ok = functional_gate()
    except Exception:
        print("FAIL(correctness)")
        return 0

    if not ok:
        print("FAIL(correctness)")
        return 0

    import osiery.brake as brake

    real = brake.flex_of
    seen = {"n": 0}

    def wrapped(withy):
        seen["n"] += 1
        return real(withy)

    brake.flex_of = wrapped
    try:
        from osiery.tickets import collapse_tickets

        collapse_tickets(workload())
    except Exception:
        print("FAIL(correctness)")
        return 0
    finally:
        brake.flex_of = real

    n = seen["n"]
    print(f"count={n} threshold={THRESHOLD}")
    if n <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
