import unittest

from loomworks import drafts, frames, library


class CyclicRunTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(frames.cyclic_runs([False, False]), [])

    def test_all_raised(self):
        self.assertEqual(frames.cyclic_runs([True, True, True]), [3])

    def test_wraps_past_the_last_pick(self):
        self.assertEqual(frames.cyclic_runs([True, False, True, True]), [3])

    def test_two_runs(self):
        self.assertEqual(
            sorted(frames.cyclic_runs([True, False, True, True, False, False])),
            [1, 2],
        )


class FrameTest(unittest.TestCase):
    def test_plain_weave_alternates(self):
        draft = library.plain_weave(ends=4, picks=4)
        frame = frames.build_frame(draft)
        self.assertEqual(frame.grid[0], [True, False, True, False])
        self.assertEqual(frame.grid[1], [False, True, False, True])
        self.assertEqual(frame.up_counts, [2, 2, 2, 2])

    def test_twill_floats(self):
        draft = library.twill_2_2(ends=8, picks=4)
        frame = frames.build_frame(draft)
        self.assertEqual(frame.warp_floats[0], [2])
        self.assertEqual(sum(frame.up_counts), 16)

    def test_marks_are_scratch(self):
        draft = library.plain_weave(ends=4, picks=4)
        frame = frames.build_frame(draft)
        frame.marks[2] = 1
        frame.reset()
        self.assertEqual(list(frame.marks), [0, 0, 0, 0])


class PoolTest(unittest.TestCase):
    def setUp(self):
        self.pool = frames.FramePool()

    def test_hands_back_a_usable_frame(self):
        draft = library.twill_2_2(ends=8, picks=4)
        first = self.pool.acquire(draft)
        self.pool.release(first)
        second = self.pool.acquire(draft)
        self.assertEqual(second.signature, first.signature)
        self.assertEqual(list(second.marks), [0] * 8)

    def test_separate_drafts_do_not_mix(self):
        twill = library.twill_2_2(ends=8, picks=4)
        plain = library.plain_weave(ends=8, picks=4)
        self.pool.release(self.pool.acquire(twill))
        frame = self.pool.acquire(plain)
        self.assertEqual(frame.signature, plain.signature())
        self.assertEqual(frame.grid[0], frames.build_frame(plain).grid[0])

    def test_depth_is_bounded(self):
        draft = library.plain_weave(ends=4, picks=4)
        pool = frames.FramePool(depth=1)
        pool.release(pool.acquire(draft))
        pool.release(pool.acquire(draft))
        self.assertEqual(len(pool._idle[draft.signature()]), 1)


class InterlacementTest(unittest.TestCase):
    def test_matches_build(self):
        draft = drafts.build("tiny", [0, 1], [[0], [1]], [0, 1])
        self.assertEqual(draft.interlacement().grid, frames.build_frame(draft).grid)


if __name__ == "__main__":
    unittest.main()
