import unittest

from benchtop.link import InstrumentLink, LinkError
from benchtop.registers import well_address

from tests.fixtures import demo_link, demo_plate


class LinkTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()
        self.link = demo_link(self.plate)

    def test_reads_in_order(self):
        wells = self.plate.wells[:3]
        values = self.link.read_channels([well_address(w.row, w.col) for w in wells])
        self.assertEqual(values, (1000, 4500, 8000))

    def test_empty_read(self):
        self.assertEqual(self.link.read_channels([]), ())

    def test_unmapped_address(self):
        with self.assertRaises(LinkError):
            self.link.read_channels([0x7000])

    def test_frame_limit_respected(self):
        link = demo_link(self.plate, frame_limit=5)
        addresses = [well_address(w.row, w.col) for w in self.plate.wells]
        values = link.read_channels(addresses)
        self.assertEqual(len(values), len(addresses))

    def test_oversize_frame_rejected(self):
        link = demo_link(self.plate, frame_limit=2)
        with self.assertRaises(LinkError):
            link.exchange([0x0400, 0x0401, 0x0402])

    def test_load(self):
        link = InstrumentLink({})
        link.load(0x0400, 77)
        self.assertEqual(link.read_channels([0x0400]), (77,))


if __name__ == "__main__":
    unittest.main()
