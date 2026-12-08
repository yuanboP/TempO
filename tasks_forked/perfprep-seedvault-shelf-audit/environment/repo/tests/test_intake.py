import unittest

from vaultgrid import intake

from tests.fixtures import accession_run, build_policy


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.policy = build_policy()

    def test_place_one(self):
        placement = intake.place_one(self.policy, "SOL-2012-PE-0004")
        self.assertEqual(placement.vault, "V-COLD-1")

    def test_place_one_unclaimed(self):
        self.assertIsNone(intake.place_one(self.policy, "ZZZ-2012-PE-0004"))

    def test_place_batch(self):
        codes = accession_run(12)
        vaults = intake.place_batch(self.policy, codes)
        self.assertEqual(len(vaults), 12)
        self.assertIn("V-DRY-2", vaults)

    def test_accept_arrival(self):
        placement = intake.accept_arrival(self.policy, "HOR-2013-MX-0007")
        self.assertEqual(placement.vault, "V-DRY-2")

    def test_accept_arrival_rejects(self):
        with self.assertRaises(intake.RejectedArrival):
            intake.accept_arrival(self.policy, "ZZZ-2000-XX-0001")

    def test_daily_intake_log(self):
        arrivals = [(code, "2029-03-0%d" % (i + 1)) for i, code in
                    enumerate(accession_run(6))]
        lines = intake.daily_intake_log(self.policy, arrivals)
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[0]["received_at"], "2029-03-01")
        self.assertIn("shelf", lines[0])

    def test_free_shelves(self):
        remaining = intake.free_shelves(self.policy, accession_run(30))
        self.assertLess(remaining["V-DRY-2"], 200)


if __name__ == "__main__":
    unittest.main()
