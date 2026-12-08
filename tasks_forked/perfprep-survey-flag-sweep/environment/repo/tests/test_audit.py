import unittest

from codebook.audit import completion, missingness, value_counts

RECORDS = [
    {"age": 30, "region": "north"},
    {"age": 41},
    {"region": "east"},
]


class AuditTests(unittest.TestCase):
    def test_missingness(self):
        assert missingness(RECORDS, ["age", "region"]) == {"age": 1, "region": 1}

    def test_completion(self):
        assert completion(RECORDS, ["age", "region"]) == [1.0, 0.5, 0.5]
        assert completion(RECORDS, []) == [1.0, 1.0, 1.0]

    def test_value_counts(self):
        assert value_counts(RECORDS, "region") == {"north": 1, "east": 1}


if __name__ == "__main__":
    unittest.main()
