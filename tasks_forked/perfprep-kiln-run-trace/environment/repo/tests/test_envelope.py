import unittest

from kilnplan import ceiling_at, compile_envelope, get_kiln
from kilnplan.envelope import LADDER_TOP_C, ladder_top


class EnvelopeTests(unittest.TestCase):
    def test_ladder_spans_the_configured_range(self):
        envelope = compile_envelope(get_kiln("sk-1210"))
        self.assertEqual(envelope.ladder[0][0], 40)
        self.assertEqual(ladder_top(envelope), LADDER_TOP_C)

    def test_ceiling_falls_as_temperature_rises(self):
        envelope = compile_envelope(get_kiln("sk-1210"))
        self.assertGreater(ceiling_at(envelope, 200), ceiling_at(envelope, 1200))

    def test_envelope_is_deterministic(self):
        kiln = get_kiln("bx-40")
        self.assertEqual(compile_envelope(kiln), compile_envelope(kiln))

    def test_zone_ceilings_match_zone_count(self):
        kiln = get_kiln("bx-40")
        self.assertEqual(len(compile_envelope(kiln).zone_ceiling), kiln.element_zones)


if __name__ == "__main__":
    unittest.main()
