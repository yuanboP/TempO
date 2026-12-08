import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 12
BATCH = 300


def verdict(tag):
    print("%s(%s)" % ("PASS" if tag == "efficient" else "FAIL", tag))
    sys.exit(0 if tag == "efficient" else 1)


try:
    import assaylab.layout as layout_mod
    import assaylab.reports as reports_mod
    from assaylab.layout import Channel, Layout, UnknownChannel
    from assaylab.profiles import Profile
    from assaylab.readings import Reading
except Exception:
    traceback.print_exc()
    verdict("correctness")

certificate_rows = getattr(reports_mod, "certificate_rows", None)
if not callable(certificate_rows):
    print("assaylab.reports.certificate_rows is missing")
    verdict("correctness")


def build_layout():
    return Layout(
        [
            Channel("Au_gpt", "g/t", 1.0, 2, ("gold",)),
            Channel("Ag_gpt", "g/t", 1.0, 1, ("silver",)),
            Channel("Cu_ppm", "ppm", 0.0001, 3, ("copper",)),
            Channel("Fe_ppm", "ppm", 0.0001, 2),
            Channel("As_ppm", "ppm", 1.0, 0),
            Channel("Zn_ppm", "ppm", 0.0001, 3),
            Channel("S_pct", "%", 1.0, 2),
            Channel("Pb_ppm", "ppm", 0.0001, 3),
        ],
        "oracle",
    )


def expected(raw, factor, decimals):
    if raw is None:
        return "n/d"
    scaled = raw * factor
    if decimals == 0:
        return int(round(scaled))
    return round(scaled, decimals)


# ---- functional gate -------------------------------------------------------

layout = build_layout()
gate_readings = [
    Reading("A1", (1.234, 8.9, 4200, 51000, 17.4, 900, 3.21, None)),
    Reading("A2", (None, None, 51000, None, 3.26, 12, None, 40)),
    Reading("A3", (0.0, 1.0, 900, 33, 0.4, None, 12.345, 7)),
]
gate_profile = Profile("gate", ("gold", "As_ppm", "copper", "S_pct", "Pb_ppm"))
positions = {"gold": 0, "As_ppm": 4, "copper": 2, "S_pct": 6, "Pb_ppm": 7}

try:
    rows = certificate_rows(layout, gate_readings, gate_profile)
except Exception:
    traceback.print_exc()
    verdict("correctness")

if not isinstance(rows, list) or len(rows) != 3:
    print("expected 3 rows, got %r" % (rows,))
    verdict("correctness")

for row, reading in zip(rows, gate_readings):
    if not isinstance(row, dict):
        print("row is not a dict: %r" % (row,))
        verdict("correctness")
    want_keys = {"sample"} | set(gate_profile.codes)
    if set(row) != want_keys:
        print("keys %r, expected %r" % (sorted(row), sorted(want_keys)))
        verdict("correctness")
    if row["sample"] != reading.sample_id:
        print("sample %r, expected %r" % (row["sample"], reading.sample_id))
        verdict("correctness")
    for code, position in positions.items():
        channel = layout.channels[position]
        want = expected(reading.values[position], channel.factor, channel.decimals)
        got = row[code]
        if got != want or type(got) is not type(want):
            print("row %s code %s -> %r, expected %r" % (reading.sample_id, code, got, want))
            verdict("correctness")

if rows[0]["As_ppm"] != 17 or rows[1]["As_ppm"] != 3:
    print("rounding of a zero-decimal channel is wrong")
    verdict("correctness")

try:
    certificate_rows(layout, gate_readings, Profile("bad", ("gold", "Unobtainium")))
except UnknownChannel:
    pass
except Exception as exc:
    print("expected UnknownChannel, got %r" % (exc,))
    verdict("correctness")
else:
    print("an unknown profile code did not raise UnknownChannel")
    verdict("correctness")

# ---- cost gate -------------------------------------------------------------

counter = {"n": 0}
original = layout_mod.Layout.ordinals


def counted(self):
    counter["n"] += 1
    return original(self)


layout_mod.Layout.ordinals = counted

work_layout = build_layout()
work_readings = []
for i in range(BATCH):
    work_readings.append(
        Reading(
            "S%04d" % i,
            (
                None if i % 11 == 0 else 0.5 + i * 0.01,
                1.0 + i * 0.02,
                800 + i,
                20000 + i * 3,
                float(i % 40),
                None if i % 7 == 0 else 300 + i,
                1.0 + (i % 9) * 0.5,
                40 + i,
            ),
        )
    )
work_profile = Profile(
    "client",
    ("gold", "silver", "copper", "Fe_ppm", "As_ppm", "S_pct"),
)

counter["n"] = 0
try:
    produced = certificate_rows(work_layout, work_readings, work_profile)
except Exception:
    traceback.print_exc()
    layout_mod.Layout.ordinals = original
    verdict("correctness")
observed = counter["n"]
layout_mod.Layout.ordinals = original

print("Layout.ordinals() calls on first use: %d (threshold %d)" % (observed, THRESHOLD))

if len(produced) != BATCH:
    print("expected %d rows on the workload, got %d" % (BATCH, len(produced)))
    verdict("correctness")

if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
