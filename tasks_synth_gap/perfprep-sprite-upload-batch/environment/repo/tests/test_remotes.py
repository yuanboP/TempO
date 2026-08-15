import os
import tempfile
import unittest

from assetpipe.remotes import DirectoryRemote


class DirectoryRemoteTests(unittest.TestCase):
    def test_write_creates_nested_paths(self):
        with tempfile.TemporaryDirectory() as root:
            channel = DirectoryRemote(root).connect()
            channel.write("texture/grass", b"green")
            channel.release()
            with open(os.path.join(root, "texture", "grass"), "rb") as handle:
                self.assertEqual(handle.read(), b"green")


if __name__ == "__main__":
    unittest.main()
