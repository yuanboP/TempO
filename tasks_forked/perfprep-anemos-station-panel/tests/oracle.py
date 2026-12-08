
"""Oracle for perfprep-anemos-station-panel.

Functional gate: one tile per reported gauge, agreeing with the package's own single
tile, unreported gauges left out, repeats collapsed, and the empty name list.

Cost gate: round trips, instrumented from outside. The link carries a whole batch in one
exchange, which is what the readings path already relies on.
"""

import sys

THRESHOLD = 6


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from anemos import Link
    import anemos.dashboard as dashboard
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(dashboard, "panel"):
    emit("FAIL(correctness)", "anemos.dashboard.panel is not defined")

panel = dashboard.panel

CALLS = {"trip": 0}
_original_exchange = Link.exchange


def _counting_exchange(self, names):
    CALLS["trip"] += 1
    return _original_exchange(self, names)


def build():
    series = {}
    for i in range(300):
        # One gauge reports nothing, so the empty-run summary is exercised.
        series[f"g{i}"] = [] if i == 17 else [round(1.0 + ((i * 7 + j) % 40) / 4, 3)
                                              for j in range(1 + i % 25)]
    return Link(series)


NAMES = [f"g{i}" for i in range(300)] + [f"absent{i}" for i in range(20)] + ["g0", "g17"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Link.exchange = _counting_exchange
CALLS["trip"] = 0
panel(build(), NAMES)
observed = CALLS["trip"]
Link.exchange = _original_exchange

# ---------------------------------------------------------------- functional gate
link = build()
expected = {}
for name in NAMES:
    if name in expected:
        continue
    got_tile = dashboard.tile(link, name)
    if got_tile is not None:
        expected[name] = got_tile

try:
    got = panel(link, NAMES)
except Exception as exc:
    emit("FAIL(correctness)", f"panel raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "panel should return a dict")
if set(got) != set(expected):
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)", f"missing {missing[:3]}, unexpected {extra[:3]}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if any(n.startswith("absent") for n in got):
    emit("FAIL(correctness)", "an unreported gauge should be left out")
if expected.get("g17") != {"n": 0, "mean": None, "peak": None}:
    emit("FAIL(correctness)", "a gauge that reports nothing should still get a tile")

if panel(link, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

print(f"NOTE round trips for a {len(NAMES)}-gauge panel: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
