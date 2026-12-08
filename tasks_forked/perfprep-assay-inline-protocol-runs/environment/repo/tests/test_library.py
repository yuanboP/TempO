import unittest

from assaylab.library import ProtocolLibrary, UnknownProtocol

from tests.fixtures import SOIL, WATER, library


class LibraryTests(unittest.TestCase):
    def test_names_are_sorted(self):
        self.assertEqual(library().names(), ["soil", "water"])

    def test_protocol_round_trips_the_source(self):
        lib = library()
        self.assertIn("turbidity", lib.source("water"))
        self.assertEqual(lib.channels("water"), ["ph", "turbidity"])

    def test_same_name_gives_the_same_protocol(self):
        lib = library()
        self.assertIs(lib.protocol("water"), lib.protocol("water"))

    def test_replacing_a_source_replaces_the_protocol(self):
        lib = ProtocolLibrary({"water": WATER})
        first = lib.protocol("water")
        lib.add("water", SOIL)
        second = lib.protocol("water")
        self.assertIsNot(first, second)
        self.assertEqual(list(second.required), ["lead", "moisture"])

    def test_unknown_name(self):
        with self.assertRaises(UnknownProtocol):
            library().protocol("air")

    def test_membership_and_length(self):
        lib = library()
        self.assertIn("soil", lib)
        self.assertEqual(len(lib), 2)
        self.assertEqual(list(lib), ["soil", "water"])

    def test_remove(self):
        lib = library()
        lib.remove("soil")
        self.assertEqual(lib.names(), ["water"])
        with self.assertRaises(UnknownProtocol):
            lib.remove("soil")


if __name__ == "__main__":
    unittest.main()
