#!/usr/bin/env python3
from pathlib import Path

path = Path("inletvac/report.py")
text = path.read_text()
anchor = """def operator_names(records):
    \"\"\"Unique operator stamps in first-seen order.\"\"\"
    names = []
    for rec in records:
        if rec.operator and rec.operator not in names:
            names.append(rec.operator)
    return names
"""
insert = """def operator_names(records):
    \"\"\"Unique operator stamps in first-seen order.\"\"\"
    names = []
    for rec in records:
        if rec.operator and rec.operator not in names:
            names.append(rec.operator)
    return names


def pull_route(inlets, operator, truck, tank_litres=2500):
    from inletvac.shift import OpsShift

    shift = OpsShift(operator=operator, truck=truck, tank_litres=tank_litres)
    records = []
    for inlet in inlets:
        rec = shift.circuit.draw(inlet)
        records.append(
            rec._replace(operator=operator, truck=truck)
        )
    return records
"""
if "def pull_route(" in text:
    raise SystemExit("pull_route already present")
if anchor not in text:
    raise SystemExit("anchor not found")
path.write_text(text.replace(anchor, insert, 1))
