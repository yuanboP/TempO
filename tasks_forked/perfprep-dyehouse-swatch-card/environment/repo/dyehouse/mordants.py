"""Mordant affinity table.

Values are taken from the house record book: (uptake, ionic weight, code).
The table is small but every dyestuff has to be scored against all of it,
because affinity is not monotonic in either column.
"""

MORDANT_TABLE = {
    "alum": (0.181, 3, "AL"),
    "alum-cream": (0.194, 4, "AC"),
    "chrome": (0.223, 5, "CR"),
    "chrome-acid": (0.241, 6, "CA"),
    "copper": (0.166, 4, "CU"),
    "copper-blue": (0.172, 5, "CB"),
    "iron": (0.204, 7, "FE"),
    "iron-liquor": (0.219, 8, "FL"),
    "tin": (0.157, 2, "SN"),
    "tin-crystal": (0.163, 3, "SC"),
    "tannin": (0.238, 9, "TA"),
    "tannin-gall": (0.247, 10, "TG"),
    "tannin-sumac": (0.252, 11, "TS"),
    "soda": (0.131, 2, "SO"),
    "soda-ash": (0.139, 3, "SA"),
    "lime": (0.148, 4, "LI"),
    "lime-slaked": (0.154, 5, "LS"),
    "urine-vat": (0.211, 6, "UV"),
    "bran": (0.126, 1, "BR"),
    "bran-sour": (0.133, 2, "BS"),
    "oxalic": (0.229, 7, "OX"),
    "oxalic-warm": (0.235, 8, "OW"),
    "salt": (0.118, 1, "SL"),
    "salt-glauber": (0.124, 2, "SG"),
}

MORDANT_ORDER = tuple(sorted(MORDANT_TABLE))


def affinity(dyestuff, mordant, liquor_ratio):
    """Score one dyestuff against one mordant at a given liquor ratio."""
    uptake, weight, _code = MORDANT_TABLE[mordant]
    seed = 0
    for position, letter in enumerate(dyestuff):
        seed = (seed * 31 + ord(letter) * (position + 1)) % 100003
    drift = (seed % (weight * 7 + 13)) / 100.0
    return round(uptake * (1.0 + drift) / (1.0 + liquor_ratio / 40.0), 6)


def best_mordant(dyestuff, liquor_ratio):
    """The mordant this dyestuff strikes hardest onto."""
    winner = None
    winning_score = -1.0
    for mordant in MORDANT_ORDER:
        score = affinity(dyestuff, mordant, liquor_ratio)
        if score > winning_score:
            winner = mordant
            winning_score = score
    return winner, winning_score
