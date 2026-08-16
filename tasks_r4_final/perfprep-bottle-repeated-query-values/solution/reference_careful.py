from pathlib import Path

path = Path("bottle.py")
source = path.read_text()
old = "return url if not query else url + '?' + urlencode(query)"
new = "return url if not query else url + '?' + urlencode(query, doseq=True)"
if old not in source:
    raise SystemExit("expected pre-change Router.build implementation not found")
path.write_text(source.replace(old, new, 1))
