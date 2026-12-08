import sys

sys.path.insert(0, ".")

THRESHOLD = 3


def verdict(kind, note=""):
    if note:
        print(note)
    print("%s(%s)" % ("PASS" if kind == "efficient" else "FAIL", kind))
    sys.exit(0 if kind == "efficient" else 1)


try:
    from verdigris import Emitter, Manifold
    from verdigris import pressure, schedule, topology
except Exception as exc:
    verdict("correctness", "import failed: %r" % (exc,))


def manifold(n):
    bed = Manifold(name="bench", inlet_kpa=240.0)
    for i in range(n):
        bed.add(Emitter(
            tag="B%03d" % i,
            zone="zone-%d" % (i % 5),
            nominal_lpm=1.0 + (i % 7) * 0.5,
            elevation_m=(i % 6) * 0.35,
            aliases=("head-%d" % i,),
        ))
    return bed


def expected(bed, requests):
    lookup = topology.build_lookup(bed)
    rows = []
    unresolved = []
    for tag, minutes in requests:
        record = lookup.get(topology.canonical_tag(tag))
        if record is None:
            unresolved.append(tag)
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    return {"rows": rows, "unresolved": unresolved}


if not hasattr(schedule, "soak_plan"):
    verdict("correctness", "schedule.soak_plan is missing")

small = manifold(8)
cases = [
    [(" b-002 ", 10), ("HEAD-4", 5), ("nope", 3), ("B002", 7), ("b005", 0)],
    [("head-7", 12)],
    [("qq", 1), ("  ", 2)],
    [],
]
for requests in cases:
    try:
        got = schedule.soak_plan(small, list(requests))
    except Exception as exc:
        verdict("correctness", "soak_plan raised on %r: %r" % (requests, exc))
    want = expected(small, requests)
    if got != want:
        verdict("correctness", "wrong result for %r\n  got  %r\n  want %r" % (requests, got, want))

calls = {"n": 0}
real_curve = pressure.compensation_curve


def counted(bed):
    calls["n"] += 1
    return real_curve(bed)


pressure.compensation_curve = counted

big = manifold(60)
workload = [("B%03d" % (i % 60), 5) for i in range(48)]
try:
    out = schedule.soak_plan(big, workload)
except Exception as exc:
    pressure.compensation_curve = real_curve
    verdict("correctness", "soak_plan raised on the workload: %r" % (exc,))
pressure.compensation_curve = real_curve

if len(out.get("rows", [])) != 48 or out.get("unresolved") != []:
    verdict("correctness", "workload result is wrong: %d rows, unresolved=%r"
            % (len(out.get("rows", [])), out.get("unresolved")))

observed = calls["n"]
print("compensation_curve calls on first soak_plan: %d (threshold <= %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
