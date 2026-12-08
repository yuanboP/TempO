import unittest

from assaylab import SampleSheet, default_taxonomy

from tests.fixtures import bench_sheet, rack


class KeyingTests(unittest.TestCase):
    def test_codes_line_up_with_records(self):
        sheet = bench_sheet(24)
        self.assertEqual(len(sheet.keying.codes), 24)
        self.assertEqual(max(sheet.keying.codes), len(sheet.keying.keys) - 1)

    def test_keys_are_first_appearance_ordered(self):
        sheet = bench_sheet(16)
        first_seen = []
        for record in sheet.records:
            key = sheet.matrix_of(record)
            if key not in first_seen:
                first_seen.append(key)
        self.assertEqual(list(sheet.matrix_keys()), first_seen)

    def test_counts_add_up(self):
        sheet = bench_sheet(40)
        self.assertEqual(sum(sheet.counts_by_matrix().values()), 40)

    def test_volumes_add_up(self):
        sheet = bench_sheet(40)
        total = sum(r.volume_ml for r in sheet.records)
        self.assertAlmostEqual(sum(sheet.volume_by_matrix().values()), total)

    def test_heaviest_matrix(self):
        sheet = bench_sheet(40)
        counts = sheet.counts_by_matrix()
        self.assertEqual(counts[sheet.heaviest_matrix()], max(counts.values()))

    def test_empty_sheet(self):
        sheet = SampleSheet(default_taxonomy(), [])
        self.assertEqual(sheet.matrix_keys(), ())
        self.assertEqual(sheet.counts_by_matrix(), {})

    def test_code_of(self):
        sheet = SampleSheet(default_taxonomy(), rack(8))
        for offset, key in enumerate(sheet.matrix_keys()):
            self.assertEqual(sheet.keying.code_of(key), offset)
        self.assertEqual(sheet.keying.code_of("matrix/nope"), -1)


if __name__ == "__main__":
    unittest.main()
