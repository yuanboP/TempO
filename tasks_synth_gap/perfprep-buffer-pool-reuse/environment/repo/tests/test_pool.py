import unittest

from thumbcraft.pool import BufferPool


class BufferPoolTest(unittest.TestCase):
    def test_checkout_meets_capacity(self):
        pool = BufferPool()
        block = pool.checkout(12)
        self.assertGreaterEqual(len(block), 12)

    def test_restored_block_comes_back(self):
        pool = BufferPool()
        block = pool.checkout(8)
        pool.restore(block)
        self.assertIs(pool.checkout(4), block)

    def test_blocks_come_back_blank(self):
        pool = BufferPool()
        block = pool.checkout(4)
        block[0] = 200
        pool.restore(block)
        self.assertEqual(bytes(pool.checkout(4)), bytes(4))


if __name__ == "__main__":
    unittest.main()
