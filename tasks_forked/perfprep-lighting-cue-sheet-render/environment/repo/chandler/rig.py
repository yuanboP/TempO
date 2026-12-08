"""The loaded rig: a profile, its gamut and the patched fixtures."""

from dataclasses import dataclass

from . import spectrum
from .profiles import load_profile


@dataclass(frozen=True)
class Fixture:
    name: str
    watts: float
    home_tint: str


class Rig:
    def __init__(self, profile_name, profile, gamut, fixtures):
        self.profile_name = profile_name
        self.profile = profile
        self.gamut = gamut
        self.fixtures = dict(fixtures)

    @classmethod
    def load(cls, profile_name, fixtures):
        profile = load_profile(profile_name)
        return cls(profile_name, profile, spectrum.build_gamut(profile), fixtures)

    def watts_for(self, fixture):
        return self.fixtures[fixture].watts

    def fixture_names(self):
        return sorted(self.fixtures)
