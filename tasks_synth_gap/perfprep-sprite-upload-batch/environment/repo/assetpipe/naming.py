"""Remote key derivation."""


def remote_key(asset):
    return "%s/%s" % (asset.kind, asset.name)
