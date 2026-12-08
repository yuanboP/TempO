CONTENT = '"""Rendering of a plan as the sheet handed to the ditch riders."""\n\nfrom __future__ import annotations\n\nfrom . import topology\n\n\ndef render_header(district):\n    """The banner line at the top of a sheet."""\n    network = topology.resolve_network(district)\n    return "%s: %d channels off %s" % (\n        district.name,\n        len(network.sequence),\n        district.head(),\n    )\n\n\ndef render_sheet(district, plan):\n    """One line per row: channel, volume, route and head share."""\n    network = topology.resolve_network(district)\n    lines = []\n    for row in plan.rows:\n        route = ">".join(row.route)\n        share = topology.head_share(network, row.channel)\n        lines.append("%s %d via %s head=%d%%" % (row.channel, row.volume, route, share))\n    return lines\n\n\ndef render_shortfall(district, plan):\n    """Lines for the rows that cannot be filled as written."""\n    network = topology.resolve_network(district)\n    lines = []\n    for row in plan.rows:\n        cap = topology.deliverable(network, row.channel)\n        if row.volume > cap:\n            lines.append("%s short by %d" % (row.channel, row.volume - cap))\n    return lines\n'

import os

TARGET = os.path.join("sluice", "report.py")

with open(TARGET, "w") as handle:
    handle.write(CONTENT)

print("wrote " + TARGET)
