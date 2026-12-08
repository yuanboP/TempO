import unittest

from tapline import alerts, billing, leaks, loopback, registry, service


class ReportsTest(unittest.TestCase):
    def setUp(self):
        self.values = loopback.synthetic_values()
        self.link = loopback.loopback_link(self.values, silent={"M-0005"})

    def test_ceiling_breaches_subset(self):
        ids = registry.all_meter_ids()[:20]
        flagged = alerts.ceiling_breaches(self.link, ids)
        for mid in flagged:
            self.assertGreater(self.values[mid], registry.meter(mid).ceiling)

    def test_district_breaches(self):
        district = registry.districts()[0]
        flagged = alerts.district_breaches(self.link, district)
        for mid in flagged:
            self.assertEqual(registry.meter(mid).district, district)

    def test_cycle_charges(self):
        accs = registry.account_ids()[:4]
        lines = billing.cycle_charges(self.link, accs)
        self.assertEqual(sorted(lines), sorted(accs))
        for acc, line in lines.items():
            expected = sum(self.values[m] for m in registry.account_meters(acc)
                           if m not in line["unread"])
            self.assertEqual(line["units"], expected)

    def test_leak_suspects(self):
        district = registry.districts()[1]
        suspects = leaks.suspect_meters(self.link, district)
        for mid in suspects:
            self.assertGreaterEqual(self.values[mid],
                                    registry.meter(mid).ceiling * 0.85)

    def test_counter_lookup(self):
        row = service.counter_lookup(self.link, "M-0002")
        self.assertEqual(row["reading"], self.values["M-0002"])
        self.assertEqual(row["meter"], "M-0002")

    def test_confirm_ceiling(self):
        self.assertEqual(service.confirm_ceiling(self.link, "M-0005"), "no answer")
        self.assertIn(service.confirm_ceiling(self.link, "M-0002"), ("over", "under"))


if __name__ == "__main__":
    unittest.main()
