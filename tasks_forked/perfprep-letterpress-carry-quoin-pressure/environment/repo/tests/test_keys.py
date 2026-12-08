import unittest

from formeworks.keys import fold, folded_all, same_key


class FoldTest(unittest.TestCase):
    def test_separators_collapse(self):
        self.assertEqual(fold("Head Rule"), "head/rule")
        self.assertEqual(fold("head-rule"), "head/rule")
        self.assertEqual(fold("  HEAD__RULE "), "head/rule")

    def test_ligatures(self):
        self.assertEqual(fold("Ærial ﬁgure"), "aerial/figure")

    def test_leading_zeros_go(self):
        self.assertEqual(fold("slug 007"), "slug/7")
        self.assertEqual(fold("slug-7"), "slug/7")

    def test_article_stripped(self):
        self.assertEqual(fold("The Colophon"), "colophon")

    def test_same_key(self):
        self.assertTrue(same_key("Foot Rule", "foot_rule"))
        self.assertFalse(same_key("Foot Rule", "head rule"))

    def test_folded_all(self):
        self.assertEqual(folded_all(["Em B", "c-d"]), ["em/b", "c/d"])


if __name__ == "__main__":
    unittest.main()
