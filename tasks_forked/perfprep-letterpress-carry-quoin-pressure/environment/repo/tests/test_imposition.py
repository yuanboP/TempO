import unittest

from formeworks.chase import Chase, Sort
from formeworks.imposition import drift, held_over, merge, restack
from formeworks.proof import proof_sheet, spot_check


def pair():
    previous = Chase(
        "forme-a",
        [
            Sort("Head Rule", "brass", pressure=0.40, wear=3),
            Sort("Body 12pt", "caslon", pressure=0.25, wear=1),
        ],
    )
    revised = Chase(
        "forme-b",
        [
            Sort("head-rule", "brass", pressure=0.10, wear=0),
            Sort("Colophon", "caslon", pressure=0.50, wear=0),
        ],
    )
    return previous, revised


class ImpositionTest(unittest.TestCase):
    def test_drift(self):
        previous, revised = pair()
        added, lifted = drift(previous, revised)
        self.assertEqual(added, ["colophon"])
        self.assertEqual(lifted, ["body/12pt"])

    def test_restack_carries_wear(self):
        previous, revised = pair()
        stacked = restack(previous, revised)
        self.assertEqual([s.wear for s in stacked], [4, 0])
        self.assertEqual([s.key for s in stacked], ["head-rule", "Colophon"])
        self.assertEqual(revised.sorts[0].wear, 0)

    def test_held_over(self):
        previous, revised = pair()
        kept = held_over(previous, ["HEAD RULE", "nothing", "body-12pt"])
        self.assertEqual([s.key for s in kept], ["Head Rule", "Body 12pt"])

    def test_merge(self):
        previous, revised = pair()
        merged = merge(previous, revised)
        self.assertEqual(len(merged), 3)
        self.assertEqual(sorted(merged.keys()), ["body/12pt", "colophon", "head/rule"])

    def test_proof_sheet(self):
        previous, revised = pair()
        text = proof_sheet(previous, revised)
        self.assertIn("proof: forme-a -> forme-b", text)
        self.assertIn("wear=4", text)
        self.assertIn("set: colophon", text)
        self.assertIn("lifted: body/12pt", text)
        self.assertIn("head rule is slack", text)

    def test_spot_check(self):
        previous, _ = pair()
        self.assertEqual(
            spot_check(previous, ["head rule", "absent"]),
            [("head rule", 0.40), ("absent", 0.35)],
        )


if __name__ == "__main__":
    unittest.main()
