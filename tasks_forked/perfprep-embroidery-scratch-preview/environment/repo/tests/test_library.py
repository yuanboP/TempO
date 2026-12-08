import unittest

from stitchcraft.errors import PatternError
from stitchcraft.library import PatternLibrary

MOTIF = "thread crimson\nrun 10 0\nsatin 0 6\n"
BORDER = "thread indigo\nrun 4 0\nrepeat 6 4 0\n"


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.library = PatternLibrary({"motif": MOTIF, "border": BORDER})

    def test_names_are_sorted(self):
        self.assertEqual(self.library.names(), ["border", "motif"])

    def test_program_is_stable_for_a_name(self):
        self.assertIs(self.library.program("motif"), self.library.program("motif"))

    def test_re_registering_replaces_the_program(self):
        first = self.library.program("motif")
        self.library.register("motif", MOTIF + "run 2 2\n")
        self.assertNotEqual(first.digest, self.library.program("motif").digest)

    def test_unknown_name(self):
        with self.assertRaises(PatternError):
            self.library.program("nope")

    def test_drop_forgets_the_pattern(self):
        self.library.drop("motif")
        self.assertEqual(self.library.names(), ["border"])
