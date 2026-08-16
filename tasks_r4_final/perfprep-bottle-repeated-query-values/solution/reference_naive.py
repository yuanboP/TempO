from pathlib import Path

path = Path("bottle.py")
source = path.read_text()
old = "            return url if not query else url + '?' + urlencode(query)"
new = """            if not query:
                return url
            encoded = []
            for key, value in query.items():
                try:
                    is_sequence = not isinstance(value, (str, bytes)) and len(value) >= 0
                except TypeError:
                    is_sequence = False
                if is_sequence:
                    repeated = ''
                    prefix = []
                    for item in value:
                        prefix.append(item)
                        repeated = urlencode({key: prefix}, doseq=True)
                    encoded.append(repeated)
                else:
                    encoded.append(urlencode({key: value}))
            return url + '?' + '&'.join(encoded)"""
if old not in source:
    raise SystemExit("expected pre-change Router.build implementation not found")
path.write_text(source.replace(old, new, 1))
