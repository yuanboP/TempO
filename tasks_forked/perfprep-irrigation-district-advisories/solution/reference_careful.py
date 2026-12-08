import io

BODY = '"""Gate advisories."""\n\nfrom . import readings\n\nBAND = 0.05\n\n\ndef advisory_for(level, target):\n    "Advisory verdict for a *level* measured against *target*."\n    delta = round(level - target, 3)\n    if delta > BAND:\n        return "lower"\n    if delta < -BAND:\n        return "raise"\n    return "hold"\n\n\ndef gauge_advisory(tag, target):\n    "Advisory for one gauge, looked up by tag."\n    return advisory_for(readings.level_at(tag), target)\n\n\ndef advisory_note(gate_name, verdict, delta):\n    "One line of operator text for an advisory."\n    return "%s: %s (%+.3f)" % (gate_name, verdict, delta)\n\n\ndef district_advisories(district):\n    "Advisory row for every gate of *district*, in registry order."\n    gates = list(district.gates)\n    if not gates:\n        return []\n    levels = readings.readings_for([gate.tag for gate in gates])\n    rows = []\n    for gate in gates:\n        level = levels[gate.tag]\n        rows.append({"gate": gate.name,\n                     "verdict": advisory_for(level, gate.target),\n                     "delta": round(level - gate.target, 3)})\n    return rows\n'

with io.open("canalworks/advisories.py", "w", encoding="utf-8") as fh:
    fh.write(BODY)
print("wrote canalworks/advisories.py")
