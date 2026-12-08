import unittest

from hawser.specs import Coil, CordSpec, FIBER_FAMILIES


def sample_spec(**overrides):
    fields = dict(
        fiber="hemp",
        strand_count=3,
        yarn_tex=2400,
        twist_tpm=28.0,
        diameter_mm=16.0,
        lay="Z",
        tarred=True,
        target_break_kg=1800.0,
    )
    fields.update(overrides)
    return CordSpec(**fields)


class CordSpecTests(unittest.TestCase):
    def test_known_fibers(self):
        for fiber in FIBER_FAMILIES:
            spec = sample_spec(fiber=fiber, tarred=False)
            self.assertEqual(spec.fiber, fiber)

    def test_rejects_unknown_fiber(self):
        with self.assertRaises(ValueError):
            sample_spec(fiber="cotton")

    def test_rejects_two_strand(self):
        with self.assertRaises(ValueError):
            sample_spec(strand_count=2)

    def test_rejects_bad_lay(self):
        with self.assertRaises(ValueError):
            sample_spec(lay="X")


class CoilTests(unittest.TestCase):
    def test_coil_fields(self):
        coil = Coil(tag="C-1", length_m=120.0, mass_kg=18.5, fiber="hemp")
        self.assertEqual(coil.tag, "C-1")

    def test_rejects_empty_tag(self):
        with self.assertRaises(ValueError):
            Coil(tag="", length_m=10.0, mass_kg=1.0, fiber="hemp")


if __name__ == "__main__":
    unittest.main()
