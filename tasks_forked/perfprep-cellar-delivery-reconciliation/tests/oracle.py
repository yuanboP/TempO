
import sys

sys.path.insert(0, ".")

import cellar
from cellar import labels
from cellar.records import Bottle


def fail(kind, message):
    print("FAIL(%s): %s" % (kind, message))
    raise SystemExit(1)


def resolve():
    fn = getattr(cellar, "reconcile_delivery", None)
    if fn is None:
        try:
            import cellar.intake as intake
        except Exception as exc:
            fail("correctness", "cellar.intake does not import: %r" % (exc,))
        fn = getattr(intake, "reconcile_delivery", None)
    if fn is None:
        fail("correctness",
             "reconcile_delivery not found on cellar or cellar.intake")
    return fn


reconcile = resolve()


def b(producer, cuvee, vintage, fmt=750, bay="", slot=0):
    return Bottle(producer, cuvee, vintage, fmt, bay, slot)


def marks(report):
    return [(entry[1], entry[2]) for entry in report]


# ---------------------------------------------------------------- functional
shelf = [
    b("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    b("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
    b("Belmont", "Cuvee Rouge", 2018, 1500, "C1", 2),
    b("Domaine Ardenne", "clos-du-vent", 2016, 750, "D4", 9),
    b("Château Léoville", "Grand Vin", 2015, 750, "E3", 7),
]

delivery = [
    b("ARDENNE", "Clos-du-Vent", 2016),
    b("Belmont", "Cuvee Rouge", 2019),
    b("Belmont", "Cuvee Rouge", 2019),
    b("Belmont", "Cuvee Rouge", 2018, 1500),
    b("Ardenne", "Clos du Vent", 2016),
    b("chateau leoville", "grand vin", 2015),
    b("Sauveterre", "Le Pichet", 2020),
    b("belmont", "cuvee rouge", 2019),
]

expected = [
    ("racked", "A1-04"),
    ("new", None),
    ("duplicate", None),
    ("racked", "C1-02"),
    ("racked", "A1-04"),
    ("racked", "E3-07"),
    ("new", None),
    ("duplicate", None),
]

report = reconcile(shelf, delivery)

if not isinstance(report, list):
    fail("correctness", "expected a list, got %r" % (type(report).__name__,))
if len(report) != len(delivery):
    fail("correctness",
         "expected %d entries, got %d" % (len(delivery), len(report)))
for entry, line in zip(report, delivery):
    if len(entry) != 3:
        fail("correctness", "each entry must be a 3-tuple, got %r" % (entry,))
    if entry[0] is not line:
        fail("correctness",
             "entries must be in manifest order and carry the delivery bottle")

observed = marks(report)
if observed != expected:
    fail("correctness", "expected %r, got %r" % (expected, observed))

empty_cellar = reconcile([], [b("Sauveterre", "Le Pichet", 2020),
                              b("sauveterre", "le pichet", 2020)])
if marks(empty_cellar) != [("new", None), ("duplicate", None)]:
    fail("correctness",
         "empty cellar: expected new then duplicate, got %r"
         % (marks(empty_cellar),))

if reconcile(shelf, []) != []:
    fail("correctness", "an empty delivery must produce an empty list")

if marks(reconcile(shelf, [b("Ardenne", "Clos du Vent", 2016, 1500)])) != [
        ("new", None)]:
    fail("correctness", "a different bottle format is a different wine")


# --------------------------------------------------------------------- cost
PRODUCERS = [
    "Ardenne", "Belmont", "Corniche", "Duvalier", "Estregan", "Fauconnet",
    "Grenelle", "Hautbois", "Isambert", "Jouvence", "Kerouan", "Lavaltrie",
    "Montarel", "Noirmont", "Ombrieres", "Pellisan", "Quintrelle", "Ravenne",
    "Sauveterre", "Tourmalet",
]
CUVEES = [
    "Clos du Vent", "Cuvee Rouge", "Le Pichet", "Grand Vin", "La Palombe",
    "Vieilles Vignes", "Les Galets", "Cuvee Blanche", "Le Petit Clos",
    "Terre Haute", "La Bergerie", "Cuvee Prestige", "Les Ormes",
    "Coteaux Nord", "Reserve",
]


def make_cellar(count):
    bottles = []
    for position in range(count):
        producer = PRODUCERS[position % len(PRODUCERS)]
        cuvee = CUVEES[(position // len(PRODUCERS)) % len(CUVEES)]
        vintage = 2000 + (position % 19)
        bottles.append(b(producer, cuvee, vintage, 750,
                         "A%d" % (position % 9 + 1), position % 60 + 1))
    return bottles


def make_delivery(cellar_bottles, count):
    lines = []
    for position in range(count):
        if position % 3 == 0:
            source = cellar_bottles[(position * 7) % len(cellar_bottles)]
            lines.append(b(source.producer.upper(), source.cuvee,
                           source.vintage, source.format_ml))
        else:
            lines.append(b("Newcomer %d" % (position % 40), "Cuvee Neuve",
                           2011, 750))
    return lines


big_cellar = make_cellar(400)
big_delivery = make_delivery(big_cellar, 300)

real_normalize = labels.normalize_label
tally = {"calls": 0}


def counting_normalize(text):
    tally["calls"] += 1
    return real_normalize(text)


labels.normalize_label = counting_normalize
try:
    reconcile(big_cellar, big_delivery)
finally:
    labels.normalize_label = real_normalize

LIMIT = 5000
print("normalize_label calls on first reconcile: %d (threshold %d)"
      % (tally["calls"], LIMIT))
if tally["calls"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
