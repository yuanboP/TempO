import io
import contextlib
import unittest

from assaylab.cli import main


class CliTest(unittest.TestCase):
    def test_main_prints_three_rows(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main([])
        self.assertEqual(code, 0)
        self.assertEqual(len(buffer.getvalue().strip().splitlines()), 3)


if __name__ == "__main__":
    unittest.main()
