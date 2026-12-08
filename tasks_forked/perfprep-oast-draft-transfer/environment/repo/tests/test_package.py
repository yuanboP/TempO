import unittest

import oast


class PackageExportTests(unittest.TestCase):
    def test_public_names(self):
        for name in (
            "GrowerMark",
            "HopPocket",
            "CoolingFloor",
            "survey_rail",
            "find_pocket_by_mark",
            "hold_notice",
            "TransferLine",
        ):
            self.assertTrue(hasattr(oast, name))


if __name__ == "__main__":
    unittest.main()
