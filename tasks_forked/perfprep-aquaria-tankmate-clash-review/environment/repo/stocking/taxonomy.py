"""Clade graph and species records.

CLADES maps a clade id to (parent clade ids, traits the clade itself confers).
Traits are inherited downwards, so a species picks up everything on the chain
above its own clades.
"""


class UnknownSpecies(KeyError):
    """Raised for a species id that is not in the table."""


class UnknownClade(KeyError):
    """Raised for a clade id that is not in the graph."""


CLADES = {
    "teleost": ((), ("gill-breather",)),
    "cyprinid": (("teleost",), ("shoaling", "open-swimmer")),
    "danionin": (("cyprinid",), ("surface-oriented", "fast-mover")),
    "rasborin": (("cyprinid",), ("mid-water",)),
    "barbin": (("cyprinid",), ("fin-nipper",)),
    "characin": (("teleost",), ("shoaling",)),
    "tetra": (("characin",), ("mid-water",)),
    "serrasalmin": (("characin",), ("fin-nipper", "boisterous")),
    "cichlid": (("teleost",), ("territorial", "substrate-spawner")),
    "mbuna": (("cichlid",), ("rock-grazer", "hard-water", "boisterous")),
    "geophagin": (("cichlid",), ("substrate-digger", "soft-water")),
    "dwarf-cichlid": (("cichlid",), ("cave-spawner", "soft-water")),
    "anabantoid": (("teleost",), ("air-breather", "labyrinth")),
    "betta-group": (("anabantoid",), ("long-finned", "territorial")),
    "gourami-group": (("anabantoid",), ("slow-mover", "long-finned")),
    "loricariid": (("teleost",), ("substrate-dweller", "algae-grazer")),
    "corydoradin": (("teleost",), ("substrate-dweller", "shoaling", "soft-substrate")),
    "loach": (("teleost",), ("substrate-dweller", "substrate-digger")),
    "killifish": (("teleost",), ("surface-oriented", "soft-water")),
    "livebearer": (("teleost",), ("mid-water", "hard-water")),
    "atyid-shrimp": ((), ("invertebrate", "micro-grazer")),
    "nerite-snail": ((), ("invertebrate", "algae-grazer")),
}


class SpeciesRecord(object):
    """One row of the species table."""

    __slots__ = (
        "species_id",
        "common_name",
        "clades",
        "own_traits",
        "adult_cm",
        "min_group",
        "temp_lo",
        "temp_hi",
    )

    def __init__(self, species_id, common_name, clades, own_traits,
                 adult_cm, min_group, temp_lo, temp_hi):
        self.species_id = species_id
        self.common_name = common_name
        self.clades = tuple(clades)
        self.own_traits = tuple(own_traits)
        self.adult_cm = adult_cm
        self.min_group = min_group
        self.temp_lo = temp_lo
        self.temp_hi = temp_hi

    def __repr__(self):
        return "SpeciesRecord(%r)" % (self.species_id,)


_ROWS = (
    ("brachydanio-rerio", "zebra danio", ("danionin",), (), 4.0, 8, 18, 24),
    ("celestichthys-margaritatus", "celestial pearl danio", ("danionin",), (), 2.5, 8, 22, 26),
    ("devario-albolineatus", "pearl danio", ("danionin",), (), 6.0, 8, 22, 27),
    ("danio-choprae", "glowlight danio", ("danionin",), (), 3.0, 8, 22, 26),
    ("trigonostigma-heteromorpha", "harlequin rasbora", ("rasborin",), (), 4.5, 8, 23, 27),
    ("boraras-brigittae", "chili rasbora", ("rasborin",), (), 2.0, 10, 24, 28),
    ("trigonostigma-espei", "lambchop rasbora", ("rasborin",), (), 3.5, 8, 23, 28),
    ("boraras-merah", "phoenix rasbora", ("rasborin",), (), 2.0, 10, 24, 28),
    ("puntigrus-tetrazona", "tiger barb", ("barbin",), ("boisterous",), 7.0, 8, 22, 27),
    ("puntius-titteya", "cherry barb", ("barbin",), (), 5.0, 6, 23, 27),
    ("pethia-padamya", "odessa barb", ("barbin",), (), 6.0, 6, 20, 26),
    ("pethia-conchonius", "rosy barb", ("barbin",), (), 8.0, 6, 18, 24),
    ("paracheirodon-innesi", "neon tetra", ("tetra",), ("soft-water",), 3.0, 10, 21, 25),
    ("paracheirodon-axelrodi", "cardinal tetra", ("tetra",), ("soft-water",), 4.0, 10, 24, 28),
    ("hyphessobrycon-amandae", "ember tetra", ("tetra",), (), 2.0, 10, 23, 28),
    ("hemigrammus-rhodostomus", "rummynose tetra", ("tetra",), ("soft-water",), 4.5, 8, 24, 27),
    ("hyphessobrycon-herbertaxelrodi", "black neon tetra", ("tetra",), (), 4.0, 8, 23, 27),
    ("metynnis-argenteus", "silver dollar", ("serrasalmin",), (), 15.0, 5, 24, 28),
    ("myloplus-rubripinnis", "redhook myleus", ("serrasalmin",), (), 25.0, 5, 24, 28),
    ("labidochromis-caeruleus", "yellow lab", ("mbuna",), (), 11.0, 4, 24, 27),
    ("pseudotropheus-demasoni", "demasoni", ("mbuna",), (), 8.0, 6, 24, 27),
    ("iodotropheus-sprengerae", "rusty cichlid", ("mbuna",), (), 10.0, 4, 24, 27),
    ("geophagus-sveni", "red head tapajos", ("geophagin",), (), 18.0, 5, 26, 30),
    ("satanoperca-daemon", "three spot eartheater", ("geophagin",), (), 22.0, 4, 26, 30),
    ("apistogramma-cacatuoides", "cockatoo apisto", ("dwarf-cichlid",), ("long-finned",), 8.0, 2, 24, 29),
    ("mikrogeophagus-altispinosus", "bolivian ram", ("dwarf-cichlid",), (), 8.0, 2, 22, 27),
    ("mikrogeophagus-ramirezi", "german blue ram", ("dwarf-cichlid",), (), 6.0, 2, 26, 30),
    ("betta-splendens", "siamese fighter", ("betta-group",), ("slow-mover",), 6.5, 1, 24, 28),
    ("betta-imbellis", "peaceful betta", ("betta-group",), (), 5.5, 1, 24, 28),
    ("trichopodus-leerii", "pearl gourami", ("gourami-group",), (), 12.0, 2, 24, 28),
    ("trichogaster-chuna", "honey gourami", ("gourami-group",), (), 5.0, 2, 23, 28),
    ("trichopodus-microlepis", "moonlight gourami", ("gourami-group",), (), 15.0, 2, 24, 28),
    ("ancistrus-cirrhosus", "bristlenose pleco", ("loricariid",), (), 13.0, 1, 22, 27),
    ("panaqolus-maccus", "clown pleco", ("loricariid",), (), 9.0, 1, 23, 28),
    ("otocinclus-vittatus", "otocinclus", ("loricariid",), ("shoaling", "soft-water"), 4.0, 6, 22, 26),
    ("corydoras-aeneus", "bronze cory", ("corydoradin",), (), 6.5, 6, 22, 26),
    ("corydoras-panda", "panda cory", ("corydoradin",), (), 5.0, 6, 20, 25),
    ("corydoras-sterbai", "sterba cory", ("corydoradin",), (), 6.0, 6, 24, 28),
    ("corydoras-pygmaeus", "pygmy cory", ("corydoradin",), (), 2.5, 8, 22, 26),
    ("pangio-kuhlii", "kuhli loach", ("loach",), ("shoaling",), 10.0, 5, 24, 28),
    ("botia-almorhae", "yoyo loach", ("loach",), ("boisterous", "shoaling"), 13.0, 5, 23, 27),
    ("sewellia-lineolata", "hillstream loach", ("loach",), (), 6.0, 3, 20, 24),
    ("epiplatys-annulatus", "clown killi", ("killifish",), (), 3.5, 6, 23, 28),
    ("aplocheilus-lineatus", "golden wonder killi", ("killifish",), ("boisterous",), 10.0, 3, 22, 28),
    ("poecilia-reticulata", "guppy", ("livebearer",), ("long-finned",), 4.0, 3, 22, 28),
    ("poecilia-wingei", "endler", ("livebearer",), (), 3.0, 3, 23, 29),
    ("xiphophorus-maculatus", "platy", ("livebearer",), (), 5.0, 3, 20, 26),
    ("xiphophorus-hellerii", "swordtail", ("livebearer",), ("boisterous",), 10.0, 3, 20, 27),
    ("poecilia-sphenops", "molly", ("livebearer",), (), 9.0, 3, 22, 28),
    ("neocaridina-davidi", "cherry shrimp", ("atyid-shrimp",), (), 3.0, 10, 18, 26),
    ("caridina-multidentata", "amano shrimp", ("atyid-shrimp",), (), 5.0, 5, 20, 27),
    ("neritina-natalensis", "zebra nerite", ("nerite-snail",), (), 2.5, 1, 22, 28),
    ("clithon-corona", "horned nerite", ("nerite-snail",), (), 1.5, 1, 22, 28),
)

SPECIES = {}
for _row in _ROWS:
    SPECIES[_row[0]] = SpeciesRecord(*_row)
del _row

#: Shop names and older synonyms that keepers still type in.
ALIASES = {
    "zebra-danio": "brachydanio-rerio",
    "danio-rerio": "brachydanio-rerio",
    "cpd": "celestichthys-margaritatus",
    "harlequin": "trigonostigma-heteromorpha",
    "tiger-barb": "puntigrus-tetrazona",
    "neon-tetra": "paracheirodon-innesi",
    "cardinal-tetra": "paracheirodon-axelrodi",
    "rummynose": "hemigrammus-rhodostomus",
    "yellow-lab": "labidochromis-caeruleus",
    "blue-ram": "mikrogeophagus-ramirezi",
    "betta": "betta-splendens",
    "bristlenose": "ancistrus-cirrhosus",
    "oto": "otocinclus-vittatus",
    "bronze-cory": "corydoras-aeneus",
    "kuhli": "pangio-kuhlii",
    "guppy": "poecilia-reticulata",
    "cherry-shrimp": "neocaridina-davidi",
    "amano": "caridina-multidentata",
    "nerite": "neritina-natalensis",
}


def canonical_id(species_id):
    """Resolve a shop name or synonym to the id used by the species table."""
    key = str(species_id).strip().lower()
    key = ALIASES.get(key, key)
    if key not in SPECIES:
        raise UnknownSpecies(species_id)
    return key


def record(species_id):
    """Look up a canonical species id."""
    try:
        return SPECIES[species_id]
    except KeyError:
        raise UnknownSpecies(species_id) from None


def clade_parents(clade_id):
    try:
        return CLADES[clade_id][0]
    except KeyError:
        raise UnknownClade(clade_id) from None
