from stagecast.layout import ChannelSpec, FrameLayout

LAYOUT = FrameLayout(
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

RECORDS = [
    {"stamp": 30, "Stage Height": 1.9, "flow": 12.0, "temp": 8.1,
     "turbidity": 40.0, "batt": 12.6, "rain": 0.0},
    {"stamp": 10, "stage_m": 1.4, "flow": 8.5, "temp": 7.2,
     "turbidity": 22.0, "batt": 12.9, "rain": 0.0},
    {"stamp": 20, "level": 1.6, "Discharge": 9.9, "Water Temperature": 7.8,
     "turbidity": 31.0, "Battery Volts": 12.8, "Rainfall": 1.5,
     "flags": ["suspect"]},
]
