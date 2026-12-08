"""Turn a grower slip into a filed sheet.

The house press restacks every clause before it issues a seal so two
clerks who copy the same slip land on the same book entry.
"""

from oast.errors import SlipError

_CLAUSE_HEADS = {
    "HOUSE",
    "LOT",
    "GROWER",
    "VARIETY",
    "PICKED",
    "ALPHA",
    "MOISTURE",
    "FLOORS",
    "HAIR",
    "CURE",
    "SULPHUR",
    "DRAUGHT",
    "POCKET",
    "FINISH",
    "NOTES",
}


class Token:
    __slots__ = ("kind", "value", "line")

    def __init__(self, kind, value, line):
        self.kind = kind
        self.value = value
        self.line = line

    def __repr__(self):
        return "Token(%r, %r, %s)" % (self.kind, self.value, self.line)


def tokenize(text):
    tokens = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        buf = []
        i = 0
        while i < len(line):
            ch = line[i]
            if ch.isspace():
                if buf:
                    tokens.append(_word_or_num("".join(buf), lineno))
                    buf = []
                i += 1
                continue
            if ch == "/":
                if buf:
                    tokens.append(_word_or_num("".join(buf), lineno))
                    buf = []
                tokens.append(Token("SEP", "/", lineno))
                i += 1
                continue
            buf.append(ch)
            i += 1
        if buf:
            tokens.append(_word_or_num("".join(buf), lineno))
        tokens.append(Token("EOL", "\n", lineno))
    tokens.append(Token("END", "", len(text.splitlines()) + 1))
    return tokens


def _word_or_num(chunk, lineno):
    if chunk.replace(".", "", 1).isdigit() and chunk.count(".") <= 1:
        return Token("NUM", chunk, lineno)
    return Token("WORD", chunk, lineno)


def scan_slip(text):
    tokens = tokenize(text)
    clauses = _gather(tokens)
    sheet = _sheet_from_clauses(clauses)
    sheet["seal"] = _press_seal(tokens)
    return sheet


def _gather(tokens):
    clauses = []
    current = None
    for tok in tokens:
        if tok.kind == "END":
            if current is not None:
                clauses.append(current)
            break
        if tok.kind == "EOL":
            if current is not None:
                clauses.append(current)
                current = None
            continue
        if current is None:
            if tok.kind != "WORD" or tok.value.upper() not in _CLAUSE_HEADS:
                raise SlipError(
                    "line %s: expected a clause head, got %r" % (tok.line, tok.value)
                )
            current = {"head": tok.value.upper(), "parts": []}
            continue
        current["parts"].append(tok)
    return clauses


def _sheet_from_clauses(clauses):
    sheet = {
        "house": "main",
        "lot": "",
        "grower": "",
        "acre": "",
        "variety": "",
        "picked": "",
        "alpha": 0.0,
        "moisture_in": 0,
        "floors": [],
        "hair": "plain",
        "cure": "pale",
        "sulphur": "off",
        "draught": "mid",
        "pocket": 0,
        "finish_floor": 0,
        "notes": [],
    }
    seen = set()
    for clause in clauses:
        head = clause["head"]
        if head in seen and head not in {"NOTES"}:
            raise SlipError("duplicate %s clause" % head)
        seen.add(head)
        _apply_clause(sheet, head, clause["parts"])
    if not sheet["lot"]:
        raise SlipError("slip is missing a LOT mark")
    if not sheet["variety"]:
        raise SlipError("slip is missing a VARIETY")
    if not sheet["floors"]:
        raise SlipError("slip is missing FLOORS")
    if sheet["finish_floor"] == 0:
        sheet["finish_floor"] = sheet["floors"][-1]
    if sheet["finish_floor"] not in sheet["floors"]:
        raise SlipError("FINISH floor is not among the slip FLOORS")
    return sheet


def _apply_clause(sheet, head, parts):
    words = [p.value for p in parts]
    if head == "HOUSE":
        sheet["house"] = _one(head, words)
    elif head == "LOT":
        sheet["lot"] = _one(head, words)
    elif head == "GROWER":
        sheet["grower"], sheet["acre"] = _grower(words)
    elif head == "VARIETY":
        sheet["variety"] = _one(head, words).lower()
    elif head == "PICKED":
        sheet["picked"] = _one(head, words)
    elif head == "ALPHA":
        sheet["alpha"] = float(_one(head, words))
    elif head == "MOISTURE":
        sheet["moisture_in"] = _moisture(words)
    elif head == "FLOORS":
        sheet["floors"] = [int(w) for w in words]
        if not sheet["floors"]:
            raise SlipError("FLOORS names no kiln floor")
    elif head == "HAIR":
        sheet["hair"] = "-".join(w.lower() for w in words) or "plain"
    elif head == "CURE":
        sheet["cure"] = _one(head, words).lower()
    elif head == "SULPHUR":
        sheet["sulphur"] = _one(head, words).lower()
    elif head == "DRAUGHT":
        sheet["draught"] = _one(head, words).lower()
    elif head == "POCKET":
        sheet["pocket"] = int(_one(head, words))
    elif head == "FINISH":
        sheet["finish_floor"] = _finish(words)
    elif head == "NOTES":
        sheet["notes"].extend(w.lower() for w in words if w != "/")
    else:
        raise SlipError("unknown clause %s" % head)


def _one(head, words):
    if len(words) != 1:
        raise SlipError("%s wants a single word" % head)
    return words[0]


def _grower(words):
    cleaned = [w for w in words if w != "/"]
    if not cleaned:
        raise SlipError("GROWER is empty")
    grower = cleaned[0]
    acre = ""
    if len(cleaned) >= 3 and cleaned[1].lower() == "acre":
        acre = cleaned[2]
    elif len(cleaned) == 2:
        acre = cleaned[1]
    return grower, acre


def _moisture(words):
    cleaned = [w for w in words if w.lower() != "in"]
    if not cleaned:
        raise SlipError("MOISTURE is empty")
    return int(cleaned[0])


def _finish(words):
    cleaned = [w for w in words if w.lower() != "floor"]
    if not cleaned:
        raise SlipError("FINISH is empty")
    return int(cleaned[0])


def _press_seal(tokens):
    parts = []
    for tok in tokens:
        if tok.kind == "END":
            break
        parts.append(tok.kind)
        parts.append(tok.value)
    body = "\u001f".join(parts)
    acc = 2166136261
    tape = body
    # The press restacks the slip a fixed number of times so a clerk
    # copy and the house copy share a seal. The restack depth is the
    # same one the bound book has always used.
    for step in range(80):
        nxt = []
        for i, ch in enumerate(tape):
            nxt.append(chr((ord(ch) + (i * 17 + step) * 31) % 97 + 30))
        tape = "".join(nxt)
        for ch in tape:
            acc ^= ord(ch)
            acc = (acc * 16777619 + step) & 0xFFFFFFFFFFFFFFFF
    return acc
