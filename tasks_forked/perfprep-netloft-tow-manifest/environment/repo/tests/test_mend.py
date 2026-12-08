import unittest

from netloft.catalog import board_from_rows
from netloft.mend import mend_queue, twine_needed

from tests.fixtures import SAMPLE_ROWS


class MendTests(unittest.TestCase):
    def setUp(self):
        self.board = board_from_rows(SAMPLE_ROWS)

    def test_queue_skips_sound_racks(self):
        queue = mend_queue(self.board, ["N-01", "N-02", "N-03", "N-99"])
        self.assertEqual([item["rack_id"] for item in queue], ["N-02", "N-03"])
        self.assertEqual(queue[0]["priority"], "high")
        self.assertEqual(queue[1]["priority"], "normal")

    def test_twine_rolls_up_holes(self):
        needed = twine_needed(self.board, ["N-02", "N-03", "N-06"])
        self.assertEqual(needed["210/18"], 5 + 8)
        self.assertEqual(needed["210/24"], 2)


if __name__ == "__main__":
    unittest.main()
