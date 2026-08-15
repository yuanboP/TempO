"""Environment-driven configuration."""
import os

DEFAULTS = {"host": "localhost", "port": "25", "sender": "no-reply@localhost"}


def from_env(env=None, prefix="MAILROOM_"):
    """Build a settings dict from environment variables, falling back to defaults."""
    env = os.environ if env is None else env
    settings = dict(DEFAULTS)
    for key in settings:
        value = env.get(prefix + key.upper())
        if value is not None:
            settings[key] = value
    settings["port"] = int(settings["port"])
    return settings
