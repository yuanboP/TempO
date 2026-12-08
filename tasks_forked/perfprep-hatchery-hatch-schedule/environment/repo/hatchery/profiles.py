"""Breed profiles read out of a site specification sheet."""

from dataclasses import dataclass


class UnknownBreed(KeyError):
    """Raised when a breed has no row in the site sheet."""


@dataclass(frozen=True)
class BreedProfile:
    breed: str
    incubation_days: int
    tolerance_days: int
    shell: str
    frame: str

    @property
    def heavy(self):
        return self.frame == "heavy"


class ProfileBook:
    """Breed profiles keyed by breed name."""

    def __init__(self, profiles):
        self._by_breed = {p.breed: p for p in profiles}

    def __contains__(self, breed):
        return breed in self._by_breed

    def __len__(self):
        return len(self._by_breed)

    def breeds(self):
        return sorted(self._by_breed)

    def profile(self, breed):
        try:
            return self._by_breed[breed]
        except KeyError:
            raise UnknownBreed(breed)


def _to_profile(record):
    return BreedProfile(
        breed=record.breed,
        incubation_days=record.incubation_days,
        tolerance_days=record.tolerance_days,
        shell=record.shell,
        frame=record.frame,
    )


def load_book(store):
    """Return the :class:`ProfileBook` described by ``store``."""
    return ProfileBook([_to_profile(r) for r in store.load_profiles()])


def incubation_days_for(store, breed):
    """Incubation length, in days, for ``breed`` at ``store``'s site."""
    return load_book(store).profile(breed).incubation_days


def tolerance_for(store, breed):
    """Permitted drift, in days, around ``breed``'s incubation length."""
    return load_book(store).profile(breed).tolerance_days
