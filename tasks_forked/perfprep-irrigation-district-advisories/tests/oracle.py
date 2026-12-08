import sys, traceback

sys.path.insert(0, ".")

def bail(msg):
    print(msg)
    print("FAIL(correctness)")
    sys.exit(0)

try:
    from canalworks import advisories, telemetry
    from canalworks.district import load_district
    from canalworks.fixtures import FIELD_LEVELS
except Exception:
    traceback.print_exc()
    bail("import failed")

fn = getattr(advisories, "district_advisories", None)
if not callable(fn):
    bail("district_advisories is missing")


def expected(district):
    rows = []
    for gate in district.gates:
        delta = round(FIELD_LEVELS[gate.tag] - gate.target, 3)
        if delta > 0.05:
            verdict = "lower"
        elif delta < -0.05:
            verdict = "raise"
        else:
            verdict = "hold"
        rows.append({"gate": gate.name, "verdict": verdict, "delta": delta})
    return rows


# ---- functional gate ------------------------------------------------------
for code in ("EB", "NR"):
    d = load_district(code)
    try:
        got = fn(d)
    except Exception:
        traceback.print_exc()
        bail("district_advisories raised on %s" % code)
    want = expected(d)
    if not isinstance(got, list) or len(got) != len(want):
        bail("wrong row count for %s: %r" % (code, got))
    for g, w in zip(got, want):
        if not isinstance(g, dict):
            bail("row is not a dict: %r" % (g,))
        if g.get("gate") != w["gate"]:
            bail("wrong gate order for %s: %r" % (code, got))
        if g.get("verdict") != w["verdict"]:
            bail("wrong verdict for %s: %r != %r" % (w["gate"], g.get("verdict"), w["verdict"]))
        if round(float(g.get("delta")), 3) != w["delta"]:
            bail("wrong delta for %s: %r != %r" % (w["gate"], g.get("delta"), w["delta"]))

empty = load_district("EB")._replace(gates=[])
try:
    if fn(empty) != []:
        bail("empty district should give an empty list")
except Exception:
    traceback.print_exc()
    bail("district_advisories raised on an empty district")

# ---- cost gate ------------------------------------------------------------
# "WB" has not been touched above; this is its first use in this process.
counter = {"n": 0}
original = telemetry.exchange


def counting_exchange(tags):
    counter["n"] += 1
    return original(tags)


telemetry.exchange = counting_exchange
try:
    big = load_district("WB")
    rows = fn(big)
finally:
    telemetry.exchange = original

want = expected(big)
if [r.get("gate") for r in rows] != [w["gate"] for w in want]:
    bail("wrong rows for WB: %r" % (rows,))
for g, w in zip(rows, want):
    if g.get("verdict") != w["verdict"]:
        bail("wrong verdict for %s" % w["gate"])

THRESHOLD = 3
print("gates in workload: %d" % len(big.gates))
print("telemetry.exchange calls: %d (threshold <= %d)" % (counter["n"], THRESHOLD))
if counter["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
