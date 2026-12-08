import pathlib

TARGET = pathlib.Path("parcelyard/depot.py")

METHOD = '''
    def audit_manifest(self, parcels):
        """Every rule that accepts each parcel, not just the winner."""
        rows = []
        unrouted = []
        shadowed = {}
        for parcel in parcels:
            target = normalize_address(parcel.address)
            candidates = []
            winner = None
            fields = {}
            for rule in self._rules:
                hit = rule.matcher.match(target)
                if hit is None:
                    continue
                candidates.append(rule.rule_id)
                if winner is None:
                    winner = rule
                    fields = hit
                else:
                    shadowed[rule.rule_id] = shadowed.get(rule.rule_id, 0) + 1
            if winner is None:
                unrouted.append(parcel.barcode)
            rows.append({
                "barcode": parcel.barcode,
                "rule_id": winner.rule_id if winner is not None else None,
                "bin_id": winner.bin_id if winner is not None else None,
                "fields": fields,
                "candidates": candidates,
            })
        return {"rows": rows, "unrouted": unrouted, "shadowed": shadowed}
'''

source = TARGET.read_text()
assert "def audit_manifest" not in source, "already applied"
assert source.rstrip().endswith("return match_address(spec, address)"), "unexpected tail"
TARGET.write_text(source.rstrip("\n") + "\n" + METHOD)
print("applied careful -> %s" % TARGET)
