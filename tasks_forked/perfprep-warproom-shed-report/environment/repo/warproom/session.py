"""A working set of harness profiles for one pass over the shed."""

from contextlib import contextmanager

from . import profiles


class LoomSession:
    """Holds the profiles pulled out of the shed book during one pass."""

    def __init__(self):
        self._profiles = {}
        self.closed = False

    def profile_for(self, model):
        if self.closed:
            raise RuntimeError("session is closed")
        profile = self._profiles.get(model)
        if profile is None:
            profile = profiles.load_profile(model)
            self._profiles[model] = profile
        return profile

    def models_seen(self):
        return tuple(sorted(self._profiles))

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


@contextmanager
def open_session():
    session = LoomSession()
    try:
        yield session
    finally:
        session.close()
