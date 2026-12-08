"""Estate mark-roll: turn a carved scribe into a cant name."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MarkRoll:
    stamps: tuple
    aliases: tuple
    mergers: tuple
    tenants: tuple


def _fold(text):
    out = []
    for ch in text.strip().upper():
        if ch.isalnum():
            out.append(ch)
        elif ch in "-./_| ":
            continue
    return "".join(out)


def _tenant_prefix(token, tenants):
    for prefix, cant in tenants:
        folded = _fold(prefix)
        if folded and token.startswith(folded):
            rest = token[len(folded) :]
            if not rest or rest[0].isdigit():
                return cant
    return None


def cant_of(scribe, roll):
    """Return the live cant name for a scribe, following the mark-roll."""
    token = _fold(scribe)
    if not token:
        raise KeyError("empty scribe")

    for src, dst in roll.aliases:
        if _fold(src) == token:
            token = _fold(dst)
            break

    cant = None
    for row in roll.stamps:
        if _fold(row[0]) == token:
            cant = row[1]
            break

    if cant is None:
        cant = _tenant_prefix(token, roll.tenants)

    if cant is None:
        raise KeyError(scribe)

    for dead, live in roll.mergers:
        if dead == cant:
            cant = live
            break
    return cant


def cant_name(coupe, roll):
    """Cant that a coupe's scribe points at on this roll."""
    return cant_of(coupe.scribe, roll)
