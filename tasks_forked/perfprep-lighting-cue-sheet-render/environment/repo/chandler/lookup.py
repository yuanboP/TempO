"""Look a single tint up in a profile."""

from . import spectrum
from .errors import UnknownTint
from .profiles import load_profile


def resolve_tint(profile_name, tint):
    gamut = spectrum.build_gamut(load_profile(profile_name))
    try:
        return gamut[tint]
    except KeyError:
        raise UnknownTint(tint) from None
