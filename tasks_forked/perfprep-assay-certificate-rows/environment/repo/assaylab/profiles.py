"""Reporting profiles: which analytes a client wants on paper."""

from dataclasses import dataclass

from .layout import UnknownChannel


@dataclass(frozen=True)
class Profile:
    """A named list of analyte codes, spelled the client's way."""

    name: str
    codes: tuple

    def __len__(self):
        return len(self.codes)


def load_profile(name, codes):
    return Profile(name, tuple(codes))


def missing_codes(layout, profile):
    """Codes in the profile that the layout cannot supply."""
    absent = []
    for code in profile.codes:
        try:
            layout.position_of(code)
        except UnknownChannel:
            absent.append(code)
    return absent
