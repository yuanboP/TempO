from dataclasses import dataclass

from sail_loft.errors import SketchError

_REQUIRED = ("LUFF", "LEECH", "FOOT")


@dataclass(frozen=True)
class SketchSpec:
    luff: float
    leech: float
    foot: float
    gores: int = 3


def read_sketch(source):
    if source is None or not str(source).strip():
        raise SketchError("empty sketch")
    fields = {}
    for index, raw in enumerate(str(source).splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise SketchError("expected TOKEN value", line=index)
        token, text = parts[0].upper(), parts[1]
        if token == "GORES":
            try:
                value = int(text)
            except ValueError as exc:
                raise SketchError("GORES must be an integer", line=index) from exc
            if value < 1:
                raise SketchError("GORES must be at least 1", line=index)
        elif token in {"LUFF", "LEECH", "FOOT"}:
            try:
                value = float(text)
            except ValueError as exc:
                raise SketchError(f"{token} must be a number", line=index) from exc
            if value <= 0:
                raise SketchError(f"{token} must be positive", line=index)
        else:
            raise SketchError(f"unknown token {token}", line=index)
        fields[token] = value
    missing = [name for name in _REQUIRED if name not in fields]
    if missing:
        raise SketchError("missing " + ", ".join(missing))
    return SketchSpec(
        luff=fields["LUFF"],
        leech=fields["LEECH"],
        foot=fields["FOOT"],
        gores=int(fields.get("GORES", 3)),
    )
