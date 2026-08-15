lines = [
    '"""Duplicate detection."""',
    '',
    '',
    'def find_duplicates(service, paths):',
    '    """Return digests shared by two or more of the given files."""',
    '    groups = {}',
    '    with service.pool.lease() as worker:',
    '        for path in paths:',
    '            digest = worker.digest(path, service.algorithm)',
    '            groups.setdefault(digest, []).append(path)',
    '    return {digest: hits for digest, hits in groups.items() if len(hits) > 1}',
    '',
]
with open("fixity/dedupe.py", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))

with open("fixity/__init__.py", "r", encoding="utf-8") as fh:
    text = fh.read()
if "find_duplicates" not in text:
    text = text.replace(
        "from fixity.manifest import",
        "from fixity.dedupe import find_duplicates\nfrom fixity.manifest import",
        1,
    )
    text = text.replace(
        '    "diff_manifests",',
        '    "diff_manifests",\n    "find_duplicates",',
        1,
    )
with open("fixity/__init__.py", "w", encoding="utf-8") as fh:
    fh.write(text)
