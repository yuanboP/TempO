"""Rewrite shedmill/swatch.py with a vault-style recipe board."""

from pathlib import Path

PATH = Path("shedmill/swatch.py")

PATH.write_text(
    '''"""Cloth-face rows taken from a draft already on the vault."""

from __future__ import annotations

from shedmill.draft import Draft, parse_draft
from shedmill.errors import DraftError

_BOARD: dict[str, Draft] = {}


def face_row(draft: Draft, pick: int, weft: str) -> dict:
    """Visible colour of each end for one pick.

    A warp shows when its shaft is lifted; otherwise the weft shows.
    ``pick`` wraps through the treadling repeat.
    """
    if draft.repeat < 1:
        raise DraftError("draft has no treadling")
    idx = pick % draft.repeat
    lifted = draft.lifted_shafts(idx)
    face = []
    for shaft, color in zip(draft.threading, draft.warp_colors):
        face.append(color if shaft in lifted else weft)
    return {
        "pick": pick,
        "weft": weft,
        "treadle": draft.treadling[idx],
        "face": face,
    }


def paint_face(draft: Draft, wefts: list[str]) -> list[dict]:
    """Face rows for a sequence of weft throws on an existing draft."""
    return [face_row(draft, index, weft) for index, weft in enumerate(wefts)]


def visible_ends(row: dict) -> list[str]:
    return list(row["face"])


def sample_pick(source: str, pick: int, weft: str) -> dict:
    draft = _BOARD.get(source)
    if draft is None:
        draft = parse_draft(source)
        _BOARD[source] = draft
    return face_row(draft, pick, weft)
'''
)
print("applied careful sample_pick")
