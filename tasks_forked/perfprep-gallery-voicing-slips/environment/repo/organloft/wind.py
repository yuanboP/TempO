TOE_PRESSURE = {
    "west": 70,
    "east": 72,
    "great": 80,
    "swell": 75,
    "choir": 65,
    "pedal": 90,
    "solo": 110,
}

DEFAULT_TOE = 75


def toe_pressure(name):
    label = name.lower()
    for key, value in TOE_PRESSURE.items():
        if key in label:
            return value
    return DEFAULT_TOE


def toe_ratio(name):
    return toe_pressure(name) / DEFAULT_TOE
