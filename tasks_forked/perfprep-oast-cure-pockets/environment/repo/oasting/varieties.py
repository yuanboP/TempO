# English and continental hops the oast is dressed to take.
# moisture is the fraction remaining in the cone after the floor is drawn.

_VARIETIES = {
    "Fuggle": {"target_moisture": 0.10, "origin": "Kent", "alpha": 4.5},
    "Goldings": {"target_moisture": 0.09, "origin": "East Kent", "alpha": 5.0},
    "Challenger": {"target_moisture": 0.10, "origin": "Wye", "alpha": 7.0},
    "Target": {"target_moisture": 0.11, "origin": "Wye", "alpha": 11.0},
    "Saaz": {"target_moisture": 0.08, "origin": "Zatec", "alpha": 3.5},
    "Hallertau": {"target_moisture": 0.09, "origin": "Hallertau", "alpha": 4.0},
    "Cascade": {"target_moisture": 0.10, "origin": "Oregon", "alpha": 6.0},
}


def known_varieties():
    return sorted(_VARIETIES)


def lookup(variety):
    try:
        return dict(_VARIETIES[variety])
    except KeyError:
        raise KeyError("unknown hop variety: %s" % variety)


def target_moisture(variety):
    return lookup(variety)["target_moisture"]


def origin_of(variety):
    return lookup(variety)["origin"]
