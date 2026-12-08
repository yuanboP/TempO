from underwood.coupes import Coupe
from underwood.roll import load_roll
from underwood.sale import open_sale


def _require(cond, msg):
    if not cond:
        raise AssertionError(msg)


def functional_gate():
    from underwood.sale import coupes_by_cant

    roll = load_roll()
    coupes = [
        Coupe("a1", "HAW-W3-17", 3, "2024/25"),
        Coupe("a2", "ALD-E2-11", 5, "2024/25"),
        Coupe("a3", "hawthorn/w3/17", 2, "2024/25"),
        Coupe("a4", "ASH-S1-04", 4, "2023/24"),
        Coupe("a5", "CRW8", 1, "2024/25"),
        Coupe("a6", "S1-ASH-08", 6, "2024/25"),
        Coupe("a7", "SPN-00-01", 2, "2024/25"),
        Coupe("a8", "maple.p1.07", 3, "2024/25"),
    ]
    sale = open_sale(coupes, roll)
    got = coupes_by_cant(sale)
    _require(list(got.keys()) == ["hawthorn", "alder", "ashpole", "maple"], got)
    _require(got["hawthorn"] == ["a1", "a3", "a5", "a7"], got)
    _require(got["alder"] == ["a2"], got)
    _require(got["ashpole"] == ["a4", "a6"], got)
    _require(got["maple"] == ["a8"], got)
    _require(set(got["hawthorn"]) <= {c.tag for c in coupes}, got)

    empty = open_sale([], roll)
    _require(coupes_by_cant(empty) == {}, coupes_by_cant(empty))

    one = open_sale([Coupe("z", "WIT-B1-05", 9, "2021/22")], roll)
    _require(coupes_by_cant(one) == {"withy": ["z"]}, coupes_by_cant(one))

    mixed = [
        Coupe("t1", "retired-oak-1", 1, "2020/21"),
        Coupe("t2", "C1-OAK-06", 2, "2020/21"),
        Coupe("t3", "MST-00-03", 3, "2020/21"),
        Coupe("t4", "HAZ-M2-03", 1, "2020/21"),
    ]
    sale2 = open_sale(mixed, roll)
    got2 = coupes_by_cant(sale2)
    _require(list(got2.keys()) == ["oakcoppice", "hazel"], got2)
    _require(got2["oakcoppice"] == ["t1", "t2", "t3"], got2)
    _require(got2["hazel"] == ["t4"], got2)


def workload_sale():
    roll = load_roll()
    coupes = []
    n = 0
    tenants = [
        ("CRW", "hawthorn"),
        ("PTH", "alder"),
        ("VNR", "ashpole"),
        ("KBL", "hazel"),
        ("DRM", "oakcoppice"),
        ("SFT", "withy"),
        ("HGW", "birch"),
        ("LNT", "maple"),
        ("BRK", "holly"),
        ("WLD", "chestnut"),
    ]
    for i in range(80):
        prefix, _ = tenants[i % len(tenants)]
        n += 1
        coupes.append(
            Coupe(f"w{n}", f"{prefix}{100 + i}", 1 + (i % 5), "2024/25")
        )
    extra_scribes = [
        "HAW-X30-30",
        "ALD-X31-31",
        "ASH-X32-32",
        "HAZ-X33-33",
        "OAK-X34-34",
        "WIT-X35-35",
        "BIR-X36-36",
        "MAP-X37-37",
        "HOL-X38-38",
        "CHE-X39-39",
        "W3-HAW-17",
        "old-ash-04",
        "retired-oak-1",
        "SPN-00-01",
        "OSI-00-02",
        "MST-00-03",
    ]
    for scribe in extra_scribes:
        n += 1
        coupes.append(Coupe(f"w{n}", scribe, 2, "2023/24"))
    return open_sale(coupes, roll)


def main():
    try:
        functional_gate()
    except Exception:
        print("FAIL(correctness)")
        return

    sale = workload_sale()

    import underwood.marks as marks
    from underwood.sale import coupes_by_cant

    real = marks.cant_of
    observed = [0]

    def wrapped(scribe, roll):
        observed[0] += 1
        return real(scribe, roll)

    marks.cant_of = wrapped

    got = coupes_by_cant(sale)
    if not isinstance(got, dict) or not got:
        print("FAIL(correctness)")
        return
    tags = [tag for group in got.values() for tag in group]
    if len(tags) != len(sale.coupes) or len(set(tags)) != len(tags):
        print("FAIL(correctness)")
        return

    threshold = 5
    print(f"observed={observed[0]} threshold={threshold}")
    if observed[0] <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
