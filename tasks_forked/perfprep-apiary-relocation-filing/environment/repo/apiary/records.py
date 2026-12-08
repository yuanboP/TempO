"""Record shapes the registry understands."""


def _day(value):
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise ValueError("dates are written YYYY-MM-DD, got %r" % value)
    return value


def inspection_record(yard, inspection):
    return {
        "kind": "inspection",
        "ref": inspection.ref,
        "yard": yard.code,
        "parish": yard.parish,
        "hive": inspection.hive_tag,
        "on": _day(inspection.looked_on),
        "brood_frames": inspection.brood_frames,
        "varroa_drop": inspection.varroa_drop,
    }


def treatment_record(yard, treatment):
    return {
        "kind": "treatment",
        "ref": treatment.ref,
        "yard": yard.code,
        "parish": yard.parish,
        "hive": treatment.hive_tag,
        "on": _day(treatment.applied_on),
        "substance": treatment.substance,
        "grams": treatment.grams,
    }


def harvest_record(yard, harvest):
    return {
        "kind": "harvest",
        "ref": harvest.ref,
        "yard": yard.code,
        "parish": yard.parish,
        "hive": harvest.hive_tag,
        "on": _day(harvest.taken_on),
        "supers": harvest.supers,
        "kilos": round(float(harvest.kilos), 2),
    }


def relocation_record(relocation):
    return {
        "kind": "relocation",
        "ref": relocation.ref,
        "hive": relocation.hive_tag,
        "from_yard": relocation.from_yard,
        "to_yard": relocation.to_yard,
        "on": _day(relocation.moved_on),
        "hauler": relocation.hauler,
    }


def yard_record(yard):
    return {
        "kind": "yard",
        "ref": yard.code,
        "name": yard.name,
        "parish": yard.parish,
    }
