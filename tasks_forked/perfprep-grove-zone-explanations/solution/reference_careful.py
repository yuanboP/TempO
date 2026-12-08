import io

PATH = "grove/scheduler.py"

ADDITION = '''

def explain_zones(zones, readings, registry=None):
    """One explanation per zone, in the order the zones are given."""
    registry = registry if registry is not None else REGISTRY
    explanations = []
    for zone in zones:
        ruleset = registry.acquire(zone.rule_source)
        index, action, minutes = evaluate(ruleset, readings[zone.zone_id])
        if index >= 0:
            terms = [term.text for term in ruleset.clauses[index].terms]
        else:
            terms = []
        explanations.append({
            "zone": zone.zone_id,
            "clause": index,
            "action": action,
            "minutes": minutes,
            "terms": terms,
        })
    return explanations
'''

with io.open(PATH, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def explain_zones" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("patched " + PATH)
