"""Apply the tank-mate clash review (reference A)."""

import io
import os

TARGET = os.path.join("stocking", "plans.py")
ANCHOR = "_CHECKS = (_group_findings, _floor_findings, _temperature_findings, volume.bioload_findings)"

BLOCK = '''CLASH_RULES = (
    ("fin-nipper", "long-finned", "nipping"),
    ("boisterous", "slow-mover", "harassment"),
    ("boisterous", "invertebrate", "predation"),
    ("fin-nipper", "invertebrate", "predation"),
    ("hard-water", "soft-water", "chemistry"),
)


def _clash_codes(left, right):
    codes = []
    for one, other, code in CLASH_RULES:
        if (one in left and other in right) or (other in left and one in right):
            codes.append(code)
    return codes


def _clash_findings(plan):
    ids = [taxonomy.canonical_id(e.species_id) for e in plan.entries]
    table = traits.signature_map(sorted(set(ids)))
    signatures = [table.of(species_id) for species_id in ids]
    out = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            subject = "+".join(sorted((ids[i], ids[j])))
            for code in _clash_codes(signatures[i], signatures[j]):
                out.append(model.Finding("clash", subject, code))
    return out


'''

NEW_ANCHOR = ("_CHECKS = (_group_findings, _floor_findings, _temperature_findings,\n"
              "           _clash_findings, volume.bioload_findings)")


def main():
    with io.open(TARGET, encoding="utf-8") as fh:
        source = fh.read()
    if ANCHOR not in source:
        raise SystemExit("anchor not found in %s" % TARGET)
    source = source.replace(ANCHOR, BLOCK + NEW_ANCHOR, 1)
    with io.open(TARGET, "w", encoding="utf-8") as fh:
        fh.write(source)
    print("patched %s" % TARGET)


main()
