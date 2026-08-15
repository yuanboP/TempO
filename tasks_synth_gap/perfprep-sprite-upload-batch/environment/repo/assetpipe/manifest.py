"""Release manifests."""

import json

from .checksum import digest
from .naming import remote_key


class Manifest:
    def __init__(self, release):
        self.release = release
        self.assets = []

    def add(self, asset):
        self.assets.append(asset)

    def index(self):
        entries = [
            {"key": remote_key(asset), "checksum": digest(asset.payload)}
            for asset in self.assets
        ]
        payload = {"release": self.release, "entries": entries}
        return json.dumps(payload, sort_keys=True).encode("utf-8")
