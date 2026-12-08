import unittest

from grove.config import ConfigError, load_site


SITE = """
ruleset sandy
  when moisture < 30 and temp > 18 then water 6
  otherwise hold
end

ruleset loam
  when moisture < 20 then water 9
  otherwise hold
end

zone A1 sandy 12 Front bed
zone A2 sandy 9 Second bed
zone B1 loam 20 Back bed
"""


class LoadSiteTest(unittest.TestCase):
    def test_zones(self):
        zones = load_site(SITE)
        self.assertEqual([z.zone_id for z in zones], ["A1", "A2", "B1"])
        self.assertEqual(zones[0].name, "Front bed")
        self.assertEqual(zones[2].area_m2, 20.0)

    def test_zones_sharing_a_ruleset_share_its_text(self):
        zones = load_site(SITE)
        self.assertEqual(zones[0].rule_source, zones[1].rule_source)

    def test_unknown_ruleset(self):
        with self.assertRaises(ConfigError):
            load_site("ruleset a\n  otherwise hold\nend\nzone A1 b 3 Bed")

    def test_bad_ruleset_body(self):
        with self.assertRaises(ConfigError):
            load_site("ruleset a\n  when moisture < 3 then water 6\nend\n")


if __name__ == "__main__":
    unittest.main()
