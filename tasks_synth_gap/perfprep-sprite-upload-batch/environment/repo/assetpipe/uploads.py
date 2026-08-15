"""Single-asset uploads."""

from .checksum import digest
from .naming import remote_key
from .transport import Transfer


class Receipt:
    def __init__(self, key, checksum):
        self.key = key
        self.checksum = checksum


def upload(remote, asset):
    if not asset.payload:
        raise ValueError("asset %r has an empty payload" % (asset.name,))
    key = remote_key(asset)
    with Transfer(remote) as transfer:
        transfer.put(key, asset.payload)
    return Receipt(key, digest(asset.payload))
