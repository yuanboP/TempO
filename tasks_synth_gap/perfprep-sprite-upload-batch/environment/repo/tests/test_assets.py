import unittest

from assetpipe.assets import Animation, Asset


class AnimationTests(unittest.TestCase):
    def test_add_frame_assigns_sequential_names(self):
        anim = Animation("walk")
        first = anim.add_frame(b"a")
        second = anim.add_frame(b"b")
        self.assertEqual(first.name, "walk/0000")
        self.assertEqual(second.name, "walk/0001")
        self.assertEqual(first.kind, "frame")

    def test_frames_keep_payloads(self):
        anim = Animation("run")
        anim.add_frame(b"xyz")
        self.assertEqual(anim.frames[0].payload, b"xyz")


class AssetTests(unittest.TestCase):
    def test_asset_is_immutable(self):
        asset = Asset("texture", "grass", b"g")
        with self.assertRaises(AttributeError):
            asset.name = "dirt"


if __name__ == "__main__":
    unittest.main()
