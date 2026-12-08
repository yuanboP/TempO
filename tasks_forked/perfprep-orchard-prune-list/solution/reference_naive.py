import io, os
NEW = '"Season reporting for orchard blocks."\n\nfrom __future__ import annotations\n\nfrom .canopy import exposure_at\nfrom .grading import row_ranking, yield_bands\n\n\ndef _prune_list(block):\n    entries = [\n        {"tree": tree.id, "exposure": exposure_at(block, tree.id), "row": row.index}\n        for row, tree in block.all_trees()\n    ]\n    entries = [e for e in entries if e["exposure"] < block.prune_threshold]\n    entries.sort(key=lambda entry: (entry["exposure"], entry["tree"]))\n    return entries\n\n\ndef harvest_report(blocks):\n    report = []\n    for block in blocks:\n        report.append(\n            {\n                "block": block.key,\n                "name": block.name,\n                "trees": block.tree_count(),\n                "bands": yield_bands(block),\n                "rows": row_ranking(block),\n                "prune_list": _prune_list(block),\n            }\n        )\n    return report\n'
target = os.path.join('orchard', 'report.py')
with io.open(target, 'w', encoding='utf-8') as handle:
    handle.write(NEW)
print('wrote ' + target)
