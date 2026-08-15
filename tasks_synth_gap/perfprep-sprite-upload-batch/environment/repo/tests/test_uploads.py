import unittest

from assetpipe.assets import Asset
from assetpipe.checksum import digest
from assetpipe.remotes import MemoryRemote
from assetpipe.uploads import upload


class UploadTests(unittest.TestCase):
    def test_upload_stores_payload_under_key(self):
        remote = MemoryRemote()
        receipt = upload(remote, Asset("texture", "grass", b"green"))
        self.assertEqual(receipt.key, "texture/grass")
        self.assertEqual(remote.objects["texture/grass"], b"green")

    def test_receipt_checksum_matches_payload(self):
        remote = MemoryRemote()
        receipt = upload(remote, Asset("audio", "step", b"thud"))
        self.assertEqual(receipt.checksum, digest(b"thud"))

    def test_empty_payload_is_rejected(self):
        remote = MemoryRemote()
        with self.assertRaises(ValueError):
            upload(remote, Asset("texture", "void", b""))
        self.assertEqual(remote.objects, {})


if __name__ == "__main__":
    unittest.main()
