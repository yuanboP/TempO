from cooperage.cask import Cask

HOUSE_SIZES = {
    "barrel": {
        "bilge": 540,
        "inner_diameter": 500,
        "stave_thickness": 22,
        "stave_count": 16,
        "chime_inset": 24,
    },
    "hogshead": {
        "bilge": 700,
        "inner_diameter": 650,
        "stave_thickness": 26,
        "stave_count": 18,
        "chime_inset": 28,
    },
    "kilderkin": {
        "bilge": 420,
        "inner_diameter": 390,
        "stave_thickness": 18,
        "stave_count": 12,
        "chime_inset": 20,
    },
    "firkin": {
        "bilge": 340,
        "inner_diameter": 310,
        "stave_thickness": 16,
        "stave_count": 10,
        "chime_inset": 18,
    },
}


def house_cask(kind):
    spec = HOUSE_SIZES[kind]
    return Cask(
        kind=kind,
        bilge=spec["bilge"],
        inner_diameter=spec["inner_diameter"],
        stave_thickness=spec["stave_thickness"],
        stave_count=spec["stave_count"],
    )


def house_chime(kind):
    return HOUSE_SIZES[kind]["chime_inset"]
