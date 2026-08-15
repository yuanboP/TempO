import json
import unittest

from assetpipe.assets import Asset
from assetpipe.manifest import Manifest
from assetpipe.release import publish_release
from assetpipe.remotes import MemoryRemote


class ReleaseTests(unittest.TestCase):
    def test_publish_release_stores_every_asset(self):
        remote = MemoryRemote()
        manifest = Manifest("1.2.0")
        manifest.add(Asset("texture", "grass", b"green"))
        manifest.add(Asset("audio", "step", b"thud"))
        keys = publish_release(remote, manifest)
        self.assertEqual(keys, ["texture/grass", "audio/step"])
        self.assertEqual(remote.objects["audio/step"], b"thud")

    def test_publish_release_writes_index(self):
        remote = MemoryRemote()
        manifest = Manifest("1.2.0")
        manifest.add(Asset("texture", "grass", b"green"))
        publish_release(remote, manifest)
        index = json.loads(remote.objects["releases/1.2.0.json"])
        self.assertEqual(index["release"], "1.2.0")
        self.assertEqual(index["entries"][0]["key"], "texture/grass")


if __name__ == "__main__":
    unittest.main()
