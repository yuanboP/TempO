import unittest

from crucible import assay
from crucible.heats import Heat, Ingot

from tests.fixtures import make_heat


class AssayTest(unittest.TestCase):
    def test_signature_is_stable(self):
        heat = make_heat("H2001", "AA6061", 5, 3)
        self.assertEqual(assay.compute_signature(heat), assay.compute_signature(heat))

    def test_signature_depends_on_every_ingot(self):
        heat = make_heat("H2001", "AA6061", 5, 3)
        tweaked = Heat(
            heat_id=heat.heat_id,
            alloy=heat.alloy,
            ingots=heat.ingots[:-1]
            + (Ingot(code="X", mass_kg=1.0, spectrum=(("Si", 0.1),)),),
        )
        self.assertNotEqual(assay.compute_signature(heat), assay.compute_signature(tweaked))

    def test_short_stamp_is_prefix(self):
        heat = make_heat("H2002", "AA5052", 4, 9)
        self.assertEqual(assay.short_stamp(heat), assay.compute_signature(heat)[:6])

    def test_signatures_agree(self):
        left = make_heat("H2003", "AA6063", 3, 5)
        right = make_heat("H2003", "AA6063", 3, 5)
        self.assertTrue(assay.signatures_agree(left, right))


if __name__ == "__main__":
    unittest.main()
