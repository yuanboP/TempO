import unittest

from codebook.tokens import LexError, Token, tokenize


def kinds(source):
    return [token.kind for token in tokenize(source)]


class TokenTests(unittest.TestCase):
    def test_keywords_are_marked(self):
        assert kinds("age >= 18 and region == 'north'") == [
            "word", "compare", "number", "keyword", "word", "compare", "text", "end"
        ]

    def test_quotes_are_stripped(self):
        tokens = tokenize('region == "east"')
        assert tokens[2] == Token("text", "east", 0)

    def test_negative_numbers(self):
        tokens = tokenize("income < -1")
        assert tokens[2].value == -1

    def test_unreadable_character(self):
        with self.assertRaises(LexError):
            tokenize("age ~ 3")


if __name__ == "__main__":
    unittest.main()
