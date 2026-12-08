import unittest

from tallyroom import ingest
from tallyroom.codebook import Codebook


RECORDS = [
    {"attended": "Yes", "region": "North"},
    {"attended": "nope", "region": "south"},
]


class IngestTest(unittest.TestCase):
    def test_load_wave(self):
        table = ingest.load_wave(Codebook(), RECORDS, ["attended", "region"])
        self.assertEqual(len(table), 2)
        self.assertEqual(table.column("region"), ["North", "south"])

    def test_append_response(self):
        table = ingest.load_wave(Codebook(), RECORDS, ["attended", "region"])
        ingest.append_response(table, {"attended": "yes", "region": "North"})
        self.assertEqual(len(table), 3)
        self.assertEqual(table.factorize("region")[1], ["north", "south"])

    def test_describe_response(self):
        text = ingest.describe_response(
            Codebook({"nope": "no"}), RECORDS[1], ["attended", "region"]
        )
        self.assertEqual(text, "attended: no\nregion: south")

    def test_flagged_as(self):
        book = Codebook({"nope": "no"})
        self.assertTrue(ingest.flagged_as(book, RECORDS[1], "attended", "no"))
        self.assertFalse(ingest.flagged_as(book, RECORDS[0], "attended", "no"))


if __name__ == "__main__":
    unittest.main()
