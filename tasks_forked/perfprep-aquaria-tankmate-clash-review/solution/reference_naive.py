"""Apply the tank-mate clash review (reference B)."""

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


def _pair_clashes(one, other):
    return _clash_codes(traits.signature_for(one), traits.signature_for(other))


def _clash_findings(plan):
    entries = plan.entries
    out = []
    for i in range(len(entries)):
        for j in range(i + 1, len(entries)):
            one, other = entries[i].species_id, entries[j].species_id
            subject = "+".join(sorted(
                (taxonomy.canonical_id(one), taxonomy.canonical_id(other))))
            for code in _pair_clashes(one, other):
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
