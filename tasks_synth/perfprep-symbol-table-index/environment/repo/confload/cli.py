
"""The `confload --list` output."""


def lines(config):
    """One line per setting."""
    return [f"{key} = {value}" for key, value in config.items()]


def render(config):
    return "\n".join(lines(config))
