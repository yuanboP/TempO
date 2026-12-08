"""Turning a draft into a shed program.

A shed program answers, for any pick, which shafts stand up and therefore
which warp ends show on the face of the cloth.
"""

from .drafts import check_draft


class ShedProgram:
    """The sheds a draft opens, pick by pick."""

    __slots__ = ("draft", "_sheds", "_faces")

    def __init__(self, draft, sheds, faces):
        self.draft = draft
        self._sheds = sheds
        self._faces = faces

    def __len__(self):
        return len(self._sheds)

    def shed(self, pick):
        """The shafts raised on ``pick``; the treadling repeats."""
        return self._sheds[pick % len(self._sheds)]

    def face(self, pick):
        """One boolean per warp end: True where the warp lies on the face."""
        return self._faces[pick % len(self._faces)]

    def treadle(self, pick):
        """The treadle pressed on ``pick``."""
        return self.draft.treadling[pick % len(self._sheds)]

    def ends(self):
        return self.draft.ends()

    def picks(self):
        return len(self._sheds)


def _expand_lifts(draft):
    """Work the tie-up through the threading for every treadle."""
    check_draft(draft)
    shed_by_treadle = []
    face_by_treadle = []
    for risers in draft.tieup:
        risen = frozenset(risers)
        shed_by_treadle.append(risen)
        face_by_treadle.append(
            tuple(shaft in risen for shaft in draft.threading)
        )
    sheds = tuple(shed_by_treadle[t] for t in draft.treadling)
    faces = tuple(face_by_treadle[t] for t in draft.treadling)
    return sheds, faces


def compile_draft(draft):
    """Build the :class:`ShedProgram` for ``draft``."""
    sheds, faces = _expand_lifts(draft)
    return ShedProgram(draft, sheds, faces)
