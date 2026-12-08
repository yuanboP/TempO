"""Compile a range book's field roll into a seal and a mark index."""

import hashlib

from rangebook.notes import parse_lines


def compile_roll(book):
    roll = {}
    hasher = hashlib.sha256()
    current = None
    for line in parse_lines(book.blob):
        if not line:
            continue
        kind, *rest = line.split("|")
        if kind == "B":
            code, iron, position = rest
            current = {
                "code": code,
                "iron": iron,
                "position": position,
                "earmarks": [],
                "owner": "",
                "ranch": "",
            }
        elif kind == "E":
            if current is None:
                raise ValueError("earmark before brand")
            ear, style = rest
            current["earmarks"].append({"ear": ear, "style": style})
        elif kind == "O":
            if current is None:
                raise ValueError("owner before brand")
            owner, ranch = rest
            current["owner"] = owner
            current["ranch"] = ranch
        elif kind == "X":
            if current is None:
                raise ValueError("close before brand")
            rec = {
                "code": current["code"],
                "iron": current["iron"],
                "position": current["position"],
                "earmarks": list(current["earmarks"]),
                "owner": current["owner"],
                "ranch": current["ranch"],
            }
            roll[rec["code"]] = rec
            hasher.update(_canonical(rec))
            current = None
        else:
            raise ValueError("unknown field-roll line")
    if current is not None:
        raise ValueError("unterminated brand")
    return hasher.hexdigest(), roll


def _canonical(rec):
    ears = ",".join("%s:%s" % (e["ear"], e["style"]) for e in rec["earmarks"])
    payload = "|".join(
        [
            rec["code"],
            rec["iron"],
            rec["position"],
            ears,
            rec["owner"],
            rec["ranch"],
        ]
    )
    return payload.encode("utf-8")
