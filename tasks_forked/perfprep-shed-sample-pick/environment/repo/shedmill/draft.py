"""Draft recipes and the Draft they describe."""

from __future__ import annotations

from dataclasses import dataclass

from shedmill.errors import DraftError

_REQUIRED = ("SHAFTS", "THREADING", "TIEUP", "TREADLING")
_KNOWN = _REQUIRED + ("TITLE", "ENDS", "WARP")


@dataclass
class Draft:
    """A threading, tie-up and treadling ready to throw picks."""

    title: str
    shafts: int
    threading: list[int]
    tieup: dict[int, frozenset[int]]
    treadling: list[int]
    warp_colors: list[str]

    @property
    def ends(self) -> int:
        return len(self.threading)

    @property
    def repeat(self) -> int:
        return len(self.treadling)

    def lifted_shafts(self, pick: int) -> frozenset[int]:
        if not self.treadling:
            raise DraftError("draft has no treadling")
        treadle = self.treadling[pick % self.repeat]
        try:
            return self.tieup[treadle]
        except KeyError:
            raise DraftError(f"treadle {treadle} has no tie-up") from None


def parse_draft(source: str) -> Draft:
    """Turn recipe text into a Draft.

    Recipes are line-oriented. Recognised headers are TITLE, ENDS, SHAFTS,
    THREADING, TIEUP, TREADLING and WARP. Sequence fields accept grouped
    repeats written as ``N(tokens)``. Shaft and treadle numbers are 1-based.
    Lines starting with ``#`` are ignored.
    """
    fields = _collect_fields(source)
    missing = [name for name in _REQUIRED if name not in fields]
    if missing:
        raise DraftError("missing " + ", ".join(missing))

    title = fields.get("TITLE", "untitled").strip() or "untitled"
    try:
        shafts = int(fields["SHAFTS"].strip())
    except ValueError as exc:
        raise DraftError("SHAFTS must be an integer") from exc
    if shafts < 1:
        raise DraftError("SHAFTS must be at least 1")

    threading = _as_shafts(_expand_line(fields["THREADING"]), shafts, "THREADING")
    if not threading:
        raise DraftError("THREADING is empty")

    if "ENDS" in fields:
        try:
            declared = int(fields["ENDS"].strip())
        except ValueError as exc:
            raise DraftError("ENDS must be an integer") from exc
        if declared != len(threading):
            raise DraftError(
                f"ENDS {declared} does not match threading length {len(threading)}"
            )

    tieup = _parse_tieup(fields["TIEUP"], shafts)
    treadling = _as_treadles(_expand_line(fields["TREADLING"]), tieup)
    if not treadling:
        raise DraftError("TREADLING is empty")

    if "WARP" in fields:
        colors = _expand_line(fields["WARP"])
        if len(colors) != len(threading):
            raise DraftError(
                f"WARP has {len(colors)} colours, threading has {len(threading)} ends"
            )
    else:
        colors = ["natural"] * len(threading)

    return Draft(
        title=title,
        shafts=shafts,
        threading=threading,
        tieup=tieup,
        treadling=treadling,
        warp_colors=colors,
    )


def _collect_fields(source: str) -> dict[str, str]:
    if source is None:
        raise DraftError("recipe text is missing")
    fields: dict[str, str] = {}
    current: str | None = None
    chunks: dict[str, list[str]] = {}
    for raw in source.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        header, sep, rest = line.partition(" ")
        key = header.upper()
        if key in _KNOWN and (sep or rest == "" or key == header.upper()):
            # A header starts a field when the first word is a known key.
            if key in fields or key in chunks:
                raise DraftError(f"duplicate {key}")
            current = key
            chunks[key] = [rest.strip()] if rest.strip() else []
            fields[key] = rest.strip()
            continue
        if current is None:
            raise DraftError(f"unrecognised line: {raw}")
        chunks[current].append(line)
    for key, parts in chunks.items():
        fields[key] = " ".join(p for p in parts if p)
    return fields


def _tokenize(text: str) -> list[str]:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace() or ch == ",":
            i += 1
            continue
        if ch in "()":
            out.append(ch)
            i += 1
            continue
        j = i
        while j < n and not text[j].isspace() and text[j] not in "(),":
            j += 1
        out.append(text[i:j])
        i = j
    return out


def _expand_line(text: str) -> list[str]:
    tokens = _tokenize(text)
    if not tokens:
        return []
    expanded, index = _parse_seq(tokens, 0)
    if index != len(tokens):
        raise DraftError("unbalanced parentheses")
    return expanded


def _parse_seq(tokens: list[str], i: int) -> tuple[list[str], int]:
    acc: list[str] = []
    while i < len(tokens) and tokens[i] != ")":
        piece, i = _parse_item(tokens, i)
        acc.extend(piece)
    return acc, i


def _parse_item(tokens: list[str], i: int) -> tuple[list[str], int]:
    tok = tokens[i]
    if tok == "(":
        inner, i = _parse_seq(tokens, i + 1)
        if i >= len(tokens) or tokens[i] != ")":
            raise DraftError("unbalanced parentheses")
        return inner, i + 1
    i += 1
    if i < len(tokens) and tokens[i] == "(":
        inner, i = _parse_seq(tokens, i + 1)
        if i >= len(tokens) or tokens[i] != ")":
            raise DraftError("unbalanced parentheses")
        i += 1
        try:
            count = int(tok)
        except ValueError as exc:
            raise DraftError(f"repeat count is not a number: {tok}") from exc
        if count < 1:
            raise DraftError("repeat count must be positive")
        return inner * count, i
    return [tok], i


def _as_shafts(tokens: list[str], shafts: int, where: str) -> list[int]:
    values: list[int] = []
    for tok in tokens:
        try:
            shaft = int(tok)
        except ValueError as exc:
            raise DraftError(f"{where} contains a non-number: {tok}") from exc
        if shaft < 1 or shaft > shafts:
            raise DraftError(f"{where} shaft {shaft} is out of range 1..{shafts}")
        values.append(shaft)
    return values


def _parse_tieup(text: str, shafts: int) -> dict[int, frozenset[int]]:
    mapping: dict[int, frozenset[int]] = {}
    for group in text.split():
        if ":" not in group:
            raise DraftError(f"tie-up entry {group!r} needs a colon")
        left, right = group.split(":", 1)
        try:
            treadle = int(left)
        except ValueError as exc:
            raise DraftError(f"tie-up treadle is not a number: {left}") from exc
        if treadle < 1:
            raise DraftError("tie-up treadle must be at least 1")
        if treadle in mapping:
            raise DraftError(f"duplicate tie-up for treadle {treadle}")
        shafts_up = _as_shafts(_expand_line(right.replace("-", ",")), shafts, "TIEUP")
        if not shafts_up:
            raise DraftError(f"treadle {treadle} lifts no shafts")
        mapping[treadle] = frozenset(shafts_up)
    if not mapping:
        raise DraftError("TIEUP is empty")
    return mapping


def _as_treadles(tokens: list[str], tieup: dict[int, frozenset[int]]) -> list[int]:
    values: list[int] = []
    for tok in tokens:
        try:
            treadle = int(tok)
        except ValueError as exc:
            raise DraftError(f"TREADLING contains a non-number: {tok}") from exc
        if treadle not in tieup:
            raise DraftError(f"TREADLING refers to untied treadle {treadle}")
        values.append(treadle)
    return values
