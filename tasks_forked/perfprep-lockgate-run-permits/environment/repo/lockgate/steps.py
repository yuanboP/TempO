
"""The forms a check can take."""


class UnknownStep(ValueError):
    """Raised for a step the package cannot turn into a check."""


class Check:
    """A named check with its own settings."""

    def __init__(self, name, fn, settings=None):
        self.name = name
        self.fn = fn
        self.settings = dict(settings or {})

    def run(self, request):
        return self.fn(request, self.settings)


REGISTRY = {}


def register(name, fn):
    REGISTRY[name] = fn
    return name


def build(step):
    """Turn one declared step into a Check.

    A step is a name, a (name, settings) pair, a bare callable, or a
    (callable, settings) pair. Working out which, and looking a name up in the
    registry, is what this does.
    """
    settings = {}
    if isinstance(step, tuple):
        if len(step) != 2:
            raise UnknownStep(f"a step pair must be (step, settings): {step!r}")
        step, settings = step
    if callable(step):
        return Check(getattr(step, "__name__", "anonymous"), step, settings)
    if isinstance(step, str):
        fn = REGISTRY.get(step)
        if fn is None:
            raise UnknownStep(step)
        return Check(step, fn, settings)
    raise UnknownStep(repr(step))
