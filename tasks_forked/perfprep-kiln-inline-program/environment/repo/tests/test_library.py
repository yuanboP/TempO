import unittest

from kilnworks import programs
from kilnworks.library import ProgramLibrary, UnknownProgram, default_library


class LibraryTests(unittest.TestCase):
    def test_register_and_fetch(self):
        shelf = ProgramLibrary()
        shelf.register("test", "ramp 400 80")
        self.assertEqual(shelf.source("test"), "ramp 400 80")
        self.assertIn("test", shelf)
        self.assertEqual(len(shelf), 1)

    def test_key_is_source_key(self):
        shelf = ProgramLibrary()
        shelf.register("test", "ramp 400 80")
        self.assertEqual(shelf.entry("test").key, programs.source_key("ramp 400 80"))

    def test_register_rejects_bad_source(self):
        shelf = ProgramLibrary()
        with self.assertRaises(programs.ProgramError):
            shelf.register("bad", "ramp 400")
        self.assertNotIn("bad", shelf)

    def test_unknown_program(self):
        with self.assertRaises(UnknownProgram):
            ProgramLibrary().entry("nope")

    def test_names_sorted(self):
        shelf = default_library()
        self.assertEqual(shelf.names(), ["anneal-thick", "bisque-04", "glaze-6"])

    def test_for_ware(self):
        shelf = default_library()
        self.assertEqual(shelf.for_ware("glass"), ["anneal-thick"])
        self.assertEqual(shelf.for_ware("stoneware"), ["glaze-6"])

    def test_drop(self):
        shelf = default_library()
        shelf.drop("glaze-6")
        self.assertNotIn("glaze-6", shelf)
        shelf.drop("glaze-6")


if __name__ == "__main__":
    unittest.main()
