
"""Oracle for perfprep-herbarium-locate-taxa.

Functional gate: one entry per distinct name, sheets agreeing with the flora's own
index, repeats collapsed, an unknown name raising UnknownTaxon, and the empty list.

Cost gate: accession-order steps, instrumented from outside. A flora indexes its taxa
when it is compiled, which is what the determination path already reads.
"""

import sys

THRESHOLD = 3000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from herbarium import Flora, Taxon, UnknownTaxon
    import herbarium.locate as locate
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(locate, "locate_taxa"):
    emit("FAIL(correctness)", "herbarium.locate.locate_taxa is not defined")

locate_taxa = locate.locate_taxa

CALLS = {"step": 0}
_original_order = Flora.order


def _counting_order(self):
    for taxon in _original_order(self):
        CALLS["step"] += 1
        yield taxon


GENERA = ["Rosa", "Quercus", "Carex", "Salix", "Poa", "Viola", "Rubus", "Acer"]


def build():
    taxa = []
    for i in range(1500):
        taxa.append(Taxon(f"{GENERA[i % len(GENERA)]} sp{i:04d}",
                          "species" if i % 3 else "genus",
                          f"H-{i:05d}", 1850 + i % 170))
    return Flora(taxa)


flora_names = build().names()
ASKED = [flora_names[(i * 311) % len(flora_names)] for i in range(700)]
ASKED += [ASKED[0], ASKED[0]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Flora.order = _counting_order
CALLS["step"] = 0
locate_taxa(build(), ASKED)
observed = CALLS["step"]
Flora.order = _original_order

# ---------------------------------------------------------------- functional gate
flora = build()
expected = {}
for name in ASKED:
    if name not in expected:
        expected[name] = flora.named(name).sheet

try:
    got = locate_taxa(flora, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"locate_taxa raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "locate_taxa should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} names, got {len(got)}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a name")

if locate_taxa(flora, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

try:
    locate_taxa(flora, ["Never accessioned"])
except UnknownTaxon:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown name raised {exc!r}, expected UnknownTaxon")
else:
    emit("FAIL(correctness)", "an unknown name should raise UnknownTaxon")

print(f"NOTE accession-order steps for {len(set(ASKED))} names over "
      f"{len(flora)} taxa: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
