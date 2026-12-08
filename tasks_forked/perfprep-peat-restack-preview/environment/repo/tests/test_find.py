import unittest

from peatworks.clamp import chain_sods
from peatworks.find import find_sod
from peatworks.sod import Sod


class FindTests(unittest.TestCase):
    def setUp(self):
        self.a = Sod(3, "east", "E3-A")
        self.b = Sod(3, "east", "E3-B")
        self.c = Sod(4, "east", "E3-A")
        self.head = chain_sods([self.a, self.b, self.c])

    def test_first_match_on_chain(self):
        self.assertIs(find_sod(self.head, "E3-A"), self.a)
        self.assertIs(find_sod(self.head, "E3-B"), self.b)

    def test_skips_used(self):
        used = {id(self.a)}
        self.assertIs(find_sod(self.head, "E3-A", used), self.c)

    def test_missing(self):
        self.assertIsNone(find_sod(self.head, "NO-SUCH"))
        self.assertIsNone(find_sod(None, "E3-A"))


if __name__ == "__main__":
    unittest.main()
