"""Resolution of operator-facing target tokens."""

from . import naming, patch


def resolve_target(rig, token):
    """Slot addressed by a token, which may be a designation or an address."""
    tables = patch.compile_slots(rig)
    address = naming.parse_address(token)
    if address is not None:
        return tables.by_address.get(address)
    return tables.by_label.get(naming.normalize(token))
