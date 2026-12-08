"Turning parcels into chutes, one at a time or a whole wave at a time."

from . import rules


class ChuteGrouping:
    "A wave factorised by route tag, with the chute of each distinct tag."

    def __init__(self, codes, uniques, chutes):
        self.codes = list(codes)
        self.uniques = list(uniques)
        self.chutes = list(chutes)

    def __len__(self):
        return len(self.codes)

    @property
    def ngroups(self):
        return len(self.uniques)

    def chute_at(self, code):
        "The chute for the tag stored at code."
        return self.chutes[code]

    def tag_at(self, code):
        return self.uniques[code]

    def offsets(self):
        "code -> the parcel offsets carrying that code, in arrival order."
        out = {}
        for offset, code in enumerate(self.codes):
            out.setdefault(code, []).append(offset)
        return out

    def chute_labels(self):
        "Every chute this wave touches, sorted."
        return sorted(set(self.chutes))


def chute_of(parcel, chain):
    "The chute a single parcel belongs in."
    return rules.evaluate_chute(parcel.route_tag, chain)


def build_grouping(parcels, chain):
    "Factorise parcels by route tag and resolve the chute of each tag."
    codes = []
    uniques = []
    seen = {}
    for parcel in parcels:
        tag = parcel.route_tag
        code = seen.get(tag)
        if code is None:
            code = len(uniques)
            seen[tag] = code
            uniques.append(tag)
        codes.append(code)
    chutes = [rules.evaluate_chute(tag, chain) for tag in uniques]
    return ChuteGrouping(codes, uniques, chutes)
