import unittest

from apiary.filing import file_harvests, file_inspections, file_treatments, outstanding
from apiary.model import Harvest, Inspection, Treatment, Yard
from apiary.registry import RegistryGateway, Transport


class FilingTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport()
        self.gateway = RegistryGateway(self.transport)
        self.yard = Yard("Y-4", "Bell Orchard", "Ashcombe", enrolled=True)

    def test_inspections_take_their_receipts(self):
        inspections = [
            Inspection("I-1", "H-1", "2025-05-04", 6, 3),
            Inspection("I-2", "H-2", "2025-05-04", 8, 1),
        ]
        file_inspections(self.gateway, self.yard, inspections)
        self.assertEqual(inspections[0].receipt, "RCP-INS-I-1")
        self.assertEqual(inspections[1].receipt, "RCP-INS-I-2")

    def test_treatment_records_carry_the_parish(self):
        treatments = [Treatment("T-1", "H-1", "2025-08-01", "oxalic", 40)]
        file_treatments(self.gateway, self.yard, treatments)
        record = self.transport.envelopes[0]["records"][0]
        self.assertEqual(record["parish"], "Ashcombe")
        self.assertEqual(record["substance"], "oxalic")

    def test_harvest_kilos_are_rounded(self):
        harvests = [Harvest("A-1", "H-3", "2025-07-19", 2, 14.3339)]
        file_harvests(self.gateway, self.yard, harvests)
        self.assertEqual(self.transport.envelopes[0]["records"][0]["kilos"], 14.33)

    def test_outstanding_skips_what_is_lodged(self):
        done = Inspection("I-9", "H-1", "2025-05-04", 6, 3, receipt="RCP-INS-I-9")
        todo = Inspection("I-10", "H-2", "2025-05-04", 6, 3)
        self.assertEqual(outstanding([done, todo]), [todo])


if __name__ == "__main__":
    unittest.main()
