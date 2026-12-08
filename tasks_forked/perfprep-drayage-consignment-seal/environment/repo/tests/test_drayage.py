
import unittest

from drayage import (BufferSink, Chunk, CountingSink, ListConsignment, OneShot,
                     SealSink, Spent, seal_of)
from drayage.checks import empty, materialise, preview
from drayage.consign import chunk_count, width_of


def consignment():
    return ListConsignment([b"crate one", b"crate two", b"crate three"])


class TestChunk(unittest.TestCase):
    def test_bytes_and_width(self):
        c = Chunk(b"abc")
        self.assertEqual(c.bytes(), b"abc")
        self.assertEqual(c.width(), 3)

    def test_chunk_keeps_its_own(self):
        source = bytearray(b"abc")
        c = Chunk(source)
        source[0] = ord("z")
        self.assertEqual(c.bytes(), b"abc")


class TestSinks(unittest.TestCase):
    def test_counting(self):
        s = CountingSink()
        consignment().write_to(s)
        self.assertEqual(s.width, len(b"crate onecrate twocrate three"))
        self.assertEqual(s.chunks, 3)

    def test_seal_matches_seal_of(self):
        s = SealSink()
        consignment().write_to(s)
        self.assertEqual(s.seal(), seal_of(b"crate onecrate twocrate three"))

    def test_buffer(self):
        s = BufferSink()
        consignment().write_to(s)
        self.assertEqual(s.collected(), b"crate onecrate twocrate three")


class TestConsignment(unittest.TestCase):
    def test_width_and_chunks(self):
        self.assertEqual(width_of(consignment()), 29)
        self.assertEqual(chunk_count(consignment()), 3)

    def test_one_shot(self):
        c = OneShot([b"once"])
        self.assertEqual(width_of(c), 4)
        with self.assertRaises(Spent):
            width_of(c)


class TestChecks(unittest.TestCase):
    def test_materialise(self):
        self.assertEqual(materialise(consignment()), b"crate onecrate twocrate three")

    def test_preview(self):
        self.assertEqual(preview(consignment(), 5), b"crate")

    def test_empty(self):
        self.assertTrue(empty(ListConsignment([])))
        self.assertFalse(empty(consignment()))


if __name__ == "__main__":
    unittest.main()
