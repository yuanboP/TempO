"""Release publishing."""

from .naming import remote_key
from .transport import Transfer


def publish_release(remote, manifest):
    keys = []
    with Transfer(remote) as transfer:
        for asset in manifest.assets:
            key = remote_key(asset)
            transfer.put(key, asset.payload)
            keys.append(key)
        transfer.put("releases/%s.json" % manifest.release, manifest.index())
    return keys
