"""Account naming helpers."""

SEPARATOR = ":"


def root(account):
    """Top-level group of an account name."""
    return account.split(SEPARATOR, 1)[0]


def parent(account):
    """Immediate parent of an account name, or None at the root."""
    if SEPARATOR not in account:
        return None
    return account.rsplit(SEPARATOR, 1)[0]


def is_valid(account):
    """Whether an account name is well formed."""
    if not account:
        return False
    return all(part and part == part.strip() for part in account.split(SEPARATOR))
