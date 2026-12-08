
"""Looking at steps on their own."""

from .steps import UnknownStep, build


def resolve(step):
    """The check one declared step turns into."""
    return build(step)


def describe(step):
    """What a step is, without any gate."""
    check = resolve(step)
    settings = ",".join(f"{k}={v}" for k, v in sorted(check.settings.items()))
    return f"{check.name}({settings})" if settings else check.name


def declares(step, setting):
    """Whether a step carries a setting."""
    return setting in resolve(step).settings
