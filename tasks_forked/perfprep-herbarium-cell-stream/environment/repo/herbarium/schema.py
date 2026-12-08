"""Sheet schemas: the slots a specimen sheet may carry and their captions.

A schema is the machine-readable form of a printed label template. Each slot
owns one caption -- the words actually printed or written above the box -- plus
any number of historical aliases, because templates were re-typeset roughly
once a decade and the old wording keeps turning up in scans.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from functools import cached_property

from .errors import CaptionClash, UnknownCaption

_NOISE = re.compile(r"[^a-z0-9]+")

KINDS = ("text", "integer", "date", "list")


def fold_caption(text):
    """Reduce a caption to the form captions are compared in.

    Accents are dropped, case is flattened and every run of punctuation or
    whitespace becomes a single space, so that ``Collector's no.`` and
    ``COLLECTOR S NO`` fold together.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _NOISE.sub(" ", plain.casefold()).strip()


@dataclass(frozen=True)
class Slot:
    """One box on the label template."""

    key: str
    caption: str
    kind: str = "text"
    aliases: tuple = ()
    required: bool = False
    repeatable: bool = False

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError("unknown slot kind %r" % (self.kind,))

    @property
    def captions(self):
        """Every spelling this slot answers to, current caption first."""
        return (self.caption,) + tuple(self.aliases)


def build_caption_index(slots):
    """Map every folded caption and alias of ``slots`` to its position."""
    index = {}
    for position, slot in enumerate(slots):
        for caption in slot.captions:
            folded = fold_caption(caption)
            if not folded:
                raise ValueError("slot %r has an empty caption" % (slot.key,))
            claimed = index.get(folded)
            if claimed is not None and claimed != position:
                raise CaptionClash(caption, slots[claimed].key, slot.key)
            index[folded] = position
    return index


def resolve_caption(slots, caption):
    """Return the position in ``slots`` of the slot ``caption`` names."""
    try:
        return build_caption_index(slots)[fold_caption(caption)]
    except KeyError:
        raise UnknownCaption(caption) from None


@dataclass(frozen=True)
class SheetSchema:
    """An ordered collection of slots, named after the template it mirrors."""

    name: str
    slots: tuple = field(default_factory=tuple)

    def __post_init__(self):
        object.__setattr__(self, "slots", tuple(self.slots))
        seen = set()
        for slot in self.slots:
            if slot.key in seen:
                raise ValueError("duplicate slot key %r" % (slot.key,))
            seen.add(slot.key)

    @cached_property
    def caption_index(self):
        return build_caption_index(self.slots)

    @cached_property
    def by_key(self):
        return {slot.key: slot for slot in self.slots}

    @property
    def keys(self):
        return tuple(slot.key for slot in self.slots)

    @property
    def required_keys(self):
        return tuple(slot.key for slot in self.slots if slot.required)

    def slot(self, key):
        try:
            return self.by_key[key]
        except KeyError:
            raise KeyError("no slot keyed %r" % (key,)) from None

    def extend(self, *slots):
        """Return a new schema with ``slots`` appended."""
        return SheetSchema(self.name, self.slots + tuple(slots))
