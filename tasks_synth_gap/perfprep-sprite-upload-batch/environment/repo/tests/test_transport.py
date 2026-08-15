import unittest

from assetpipe.remotes import MemoryRemote
from assetpipe.transport import Transfer, TransferError


class TransferTests(unittest.TestCase):
    def test_put_after_close_fails(self):
        remote = MemoryRemote()
        transfer = Transfer(remote)
        transfer.close()
        with self.assertRaises(TransferError):
            transfer.put("a/b", b"x")

    def test_context_manager_closes(self):
        remote = MemoryRemote()
        with Transfer(remote) as transfer:
            transfer.put("a/b", b"x")
        self.assertEqual(remote.objects["a/b"], b"x")
        with self.assertRaises(TransferError):
            transfer.put("a/c", b"y")


if __name__ == "__main__":
    unittest.main()
