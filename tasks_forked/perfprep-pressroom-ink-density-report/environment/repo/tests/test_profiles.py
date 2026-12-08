import unittest

from pressroom import context, profiles


class StoreTest(unittest.TestCase):
    def test_resolve_returns_same_object(self):
        store = profiles.ProfileStore()
        first = store.resolve("kba-105", "matte-120")
        second = store.resolve("kba-105", "matte-120")
        self.assertIs(first, second)

    def test_loaded_keys(self):
        store = profiles.ProfileStore()
        store.resolve("kba-105", "matte-120")
        store.resolve("heidel-xl", "gloss-90")
        self.assertEqual(
            store.loaded(), [("heidel-xl", "gloss-90"), ("kba-105", "matte-120")]
        )

    def test_curve_for(self):
        curve = profiles.curve_for("roland-700", "uncoated-80")
        self.assertEqual(curve.press_id, "roland-700")
        self.assertEqual(curve.stock_code, "uncoated-80")

    def test_context_shares_store(self):
        store = profiles.ProfileStore()
        ctx = context.RunContext("kba-105", store)
        self.assertIs(ctx.profiles(), store)


if __name__ == "__main__":
    unittest.main()
