import unittest

from cellar.appellation import (
    AppellationIndex,
    appellation_of,
    build_index,
    descriptor,
    normalise,
)
from fixtures import SAMPLE


class NormaliseTests(unittest.TestCase):
    def test_folds_punctuation_and_case(self):
        self.assertEqual(normalise("Cotes-du-Rhone"), "cotes du rhone")
        self.assertEqual(normalise("St. Aubin"), "saint aubin")
        self.assertEqual(normalise("Chateau d'Yquem"), "chateau dyquem")

    def test_synonyms_apply_per_word(self):
        self.assertEqual(normalise("Mt Rachet"), "mont rachet")
        self.assertEqual(normalise("Cotes du Rhone Vges"), "cotes du rhone villages")

    def test_descriptor_joins_region_and_commune(self):
        self.assertEqual(descriptor(SAMPLE[0]), "cotes du rhone|gigondas")


class IndexTests(unittest.TestCase):
    def test_variant_spellings_share_a_code(self):
        index = build_index(SAMPLE)
        self.assertEqual(index.codes[0], index.codes[1])
        self.assertEqual(index.codes[2], index.codes[3])

    def test_labels_are_canonical(self):
        index = build_index(SAMPLE)
        self.assertEqual(index.labels[index.codes[0]], "Cotes Du Rhone / Gigondas")
        self.assertEqual(index.labels[index.codes[2]], "Burgundy / Saint Aubin")

    def test_index_is_positional(self):
        index = build_index(SAMPLE)
        self.assertEqual(len(index.codes), len(SAMPLE))
        self.assertIsInstance(index, AppellationIndex)
        self.assertEqual(index.distinct(), 4)

    def test_groups_collects_positions(self):
        groups = build_index(SAMPLE).groups()
        self.assertEqual(sorted(len(v) for v in groups.values()), [1, 2, 2, 2])

    def test_appellation_of_matches_the_batch_label(self):
        index = build_index(SAMPLE)
        for position, bottle in enumerate(SAMPLE):
            self.assertEqual(
                appellation_of(bottle), index.labels[index.codes[position]]
            )


if __name__ == "__main__":
    unittest.main()
