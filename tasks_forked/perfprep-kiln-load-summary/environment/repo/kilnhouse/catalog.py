"""The glaze profile book as it is stored in a studio folder."""

import json
from dataclasses import dataclass
from pathlib import Path

BOOK_NAME = "profiles.json"
DEFAULT_RAMP = 120


class UnknownGlaze(KeyError):
    """Raised when a glaze code is not listed in the profile book."""


@dataclass(frozen=True)
class Profile:
    code: str
    peak_cone: int
    hold_minutes: int
    ramp_c_per_hour: int
    atmosphere: str


class ProfileBook:
    """An immutable view of one studio folder's profile book."""

    def __init__(self, entries, revision):
        self._entries = dict(entries)
        self.revision = revision

    def get(self, code):
        return self._entries.get(code)

    def profile_for(self, code):
        try:
            return self._entries[code]
        except KeyError:
            raise UnknownGlaze(code)

    def codes(self):
        return sorted(self._entries)

    def __len__(self):
        return len(self._entries)

    def __repr__(self):
        return "ProfileBook(revision={0!r}, glazes={1})".format(
            self.revision, len(self._entries)
        )


def _coerce(raw):
    peak_cone = int(raw["peak_cone"])
    hold_minutes = int(raw["hold_minutes"])
    if hold_minutes < 0:
        raise ValueError("hold_minutes must not be negative: " + str(raw.get("code")))
    if peak_cone < -20 or peak_cone > 14:
        raise ValueError("peak_cone out of range: " + str(raw.get("code")))
    return Profile(
        code=str(raw["code"]),
        peak_cone=peak_cone,
        hold_minutes=hold_minutes,
        ramp_c_per_hour=int(raw.get("ramp_c_per_hour", DEFAULT_RAMP)),
        atmosphere=str(raw.get("atmosphere", "oxidation")),
    )


def read_profile_book(root):
    """Build the profile book for the studio folder at *root*."""
    path = Path(root) / BOOK_NAME
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    entries = {}
    for raw in payload.get("profiles", []):
        profile = _coerce(raw)
        entries[profile.code] = profile
    for alias, target in payload.get("aliases", {}).items():
        if target in entries:
            entries[str(alias)] = entries[target]
    return ProfileBook(entries, str(payload.get("revision", "0")))
