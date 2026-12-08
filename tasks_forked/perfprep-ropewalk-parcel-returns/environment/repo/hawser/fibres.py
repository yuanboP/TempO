FIBRES = {
    "hemp": {"twist": "soft", "house_denier": 120},
    "manila": {"twist": "hard", "house_denier": 200},
    "sisal": {"twist": "hard", "house_denier": 160},
    "coir": {"twist": "open", "house_denier": 90},
    "cotton": {"twist": "soft", "house_denier": 70},
    "wire": {"twist": "lang", "house_denier": 400},
}


def check_fibre(name):
    if name not in FIBRES:
        raise ValueError("unknown fibre: %r" % (name,))
    return name


def house_denier(name):
    return FIBRES[check_fibre(name)]["house_denier"]


def twist_of(name):
    return FIBRES[check_fibre(name)]["twist"]
