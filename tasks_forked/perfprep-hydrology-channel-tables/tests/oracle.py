
"""Grades stagecast.report.channel_table."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 25


def fail(kind, message=""):
    if message:
        print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


try:
    from stagecast.layout import ChannelSpec, FrameLayout
    from stagecast.frames import Frame
    from stagecast.decode import FrameDecoder
    from stagecast.rules import RuleSet, Threshold
    from stagecast import layout as layout_mod
    from stagecast import report as report_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "package does not import")

if not hasattr(report_mod, "channel_table") or not hasattr(report_mod, "ChannelTable"):
    fail("correctness", "report.channel_table / report.ChannelTable missing")


def build_layout():
    return FrameLayout(
        "GRN-04",
        (
            ChannelSpec("stage_m", "m", ("Stage Height", "level")),
            ChannelSpec("discharge_cms", "m3/s", ("flow", "Discharge")),
            ChannelSpec("water_temp_c", "C", ("temp", "Water Temperature")),
            ChannelSpec("turbidity_ntu", "NTU", ("turbidity",)),
            ChannelSpec("battery_v", "V", ("batt", "Battery Volts")),
            ChannelSpec("rainfall_mm", "mm", ("rain", "Rainfall")),
        ),
    )


# ---------------------------------------------------------------- functional
try:
    layout = build_layout()
    frames = [
        Frame(10, (1.4, 8.5, 7.2, 22.0, 12.9, 0.0)),
        Frame(20, (1.6, 9.9, 7.8, 31.0, 12.8, 1.5), frozenset({"suspect"})),
        Frame(30, (1.9, 12.0, 8.1, 40.0, 12.6, 0.0)),
        Frame(40, (2.1, None, 8.4)),
    ]

    table = report_mod.channel_table(layout, frames, ["Stage Height", "flow", "conductivity", "rain"])

    if table.station != "GRN-04":
        fail("correctness", "station is %r" % (table.station,))
    if tuple(table.labels) != ("stage_m", "discharge_cms", "conductivity", "rainfall_mm"):
        fail("correctness", "labels are %r" % (tuple(table.labels),))
    if tuple(table.stamps) != (10, 20, 30, 40):
        fail("correctness", "stamps are %r" % (tuple(table.stamps),))

    expected = (
        (1.4, 8.5, None, 0.0),
        (1.6, 9.9, None, 1.5),
        (1.9, 12.0, None, 0.0),
        (2.1, None, None, None),
    )
    got = tuple(tuple(row) for row in table.rows)
    if got != expected:
        fail("correctness", "rows are %r, expected %r" % (got, expected))

    if tuple(table.column("stage_m")) != (1.4, 1.6, 1.9, 2.1):
        fail("correctness", "column('stage_m') is %r" % (tuple(table.column("stage_m")),))
    if tuple(table.column("  STAGE-M ")) != (1.4, 1.6, 1.9, 2.1):
        fail("correctness", "column('  STAGE-M ') is %r" % (tuple(table.column("  STAGE-M ")),))
    if tuple(table.column("Rainfall.MM")) != (0.0, 1.5, 0.0, None):
        fail("correctness", "column('Rainfall.MM') is %r" % (tuple(table.column("Rainfall.MM")),))
    if tuple(table.column("conductivity")) != (None, None, None, None):
        fail("correctness", "column('conductivity') is %r" % (tuple(table.column("conductivity")),))
    try:
        table.column("battery_v")
    except KeyError:
        pass
    else:
        fail("correctness", "column('battery_v') should raise KeyError")

    empty_rows = report_mod.channel_table(build_layout(), [], ["flow"])
    if tuple(empty_rows.rows) != () or tuple(empty_rows.stamps) != ():
        fail("correctness", "empty frames should give empty rows and stamps")
    if tuple(empty_rows.labels) != ("discharge_cms",):
        fail("correctness", "empty-frame labels are %r" % (tuple(empty_rows.labels),))

    empty_cols = report_mod.channel_table(build_layout(), frames, [])
    if tuple(tuple(r) for r in empty_cols.rows) != ((), (), (), ()):
        fail("correctness", "empty labels should give one empty row per frame")
    if tuple(empty_cols.stamps) != (10, 20, 30, 40):
        fail("correctness", "empty labels should still give stamps")

    # the rest of the package must still behave
    regress_layout = build_layout()
    decoded = FrameDecoder(regress_layout).decode(
        [{"stamp": 2, "level": 1.6, "flow": 9.9}, {"stamp": 1, "stage_m": 1.4, "Discharge": 8.5}]
    )
    if [f.stamp for f in decoded] != [1, 2]:
        fail("correctness", "decoder regressed")
    if report_mod.extremes(regress_layout, decoded, "level").high != 1.6:
        fail("correctness", "extremes regressed")
    if len(RuleSet(regress_layout, [Threshold("flow", 9.0)]).breaches(decoded)) != 1:
        fail("correctness", "rules regressed")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("correctness", "channel_table raised")


# ------------------------------------------------------------- instrumented
calls = {"n": 0}
original_slot_for = FrameLayout.slot_for


def counting_slot_for(self, label):
    calls["n"] += 1
    return original_slot_for(self, label)


layout_mod.FrameLayout.slot_for = counting_slot_for

work_layout = build_layout()
work_frames = [
    Frame(i, (1.0 + i * 0.01, 8.0 + i * 0.02, 7.0, 20.0 + i, 12.5, float(i % 3)))
    for i in range(200)
]
work_labels = ["Stage Height", "flow", "Water Temperature", "rain"]

calls["n"] = 0
try:
    result = report_mod.channel_table(work_layout, work_frames, work_labels)
finally:
    layout_mod.FrameLayout.slot_for = original_slot_for

observed = calls["n"]

if len(result.rows) != 200 or len(result.rows[0]) != 4:
    fail("correctness", "workload table is shaped wrong")
if result.rows[7][0] != work_frames[7].values[0]:
    fail("correctness", "workload values are wrong")

print("slot_for calls on first channel_table: %d (threshold %d)" % (observed, THRESHOLD))

if observed > THRESHOLD:
    print("FAIL(regressed)")
    sys.exit(1)

print("PASS(efficient)")
