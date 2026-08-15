"""perfprep-sprite-upload-batch -- an asset pipeline where the correctly named singular helper uploads.upload(remote, asset) opens a fresh Transfer (one remote handshake) per asset, while the batch idiom the repo already maintains lives in release.publish_release, which holds one Transfer open for a whole manifest under release/manifest vocabulary that a grep for sprite, frame, or animation never touches. Asked to publish every frame of an animation, the implementation a competent engineer writes first is the one-line loop over upload(), which is shorter than the cheap version and silently pays one transfer open per frame; the cheap version required reading inside upload() and reproducing its key derivation and put under a single Transfer, the way the release step does."""

REPO = {}

REPO["README.md"] = '''# assetpipe

A small pipeline for publishing game assets to a remote store.

Run the tests with:

    python -m unittest discover -s tests
'''

REPO["assetpipe/__init__.py"] = '''"""assetpipe: a small asset publishing pipeline."""

__version__ = "0.4.2"
'''

REPO["assetpipe/assets.py"] = '''"""Asset and animation records."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Asset:
    kind: str
    name: str
    payload: bytes


@dataclass
class Animation:
    name: str
    frames: list = field(default_factory=list)

    def add_frame(self, payload):
        index = len(self.frames)
        frame = Asset("frame", "%s/%04d" % (self.name, index), payload)
        self.frames.append(frame)
        return frame
'''

REPO["assetpipe/naming.py"] = '''"""Remote key derivation."""


def remote_key(asset):
    return "%s/%s" % (asset.kind, asset.name)
'''

REPO["assetpipe/checksum.py"] = '''"""Payload digests."""

import hashlib


def digest(payload):
    return hashlib.sha1(payload).hexdigest()
'''

REPO["assetpipe/transport.py"] = '''"""Transfers to a remote store."""


class TransferError(Exception):
    pass


class Transfer:
    def __init__(self, remote):
        self._channel = remote.connect()
        self._closed = False

    def put(self, key, data):
        if self._closed:
            raise TransferError("transfer is closed")
        self._channel.write(key, data)

    def close(self):
        if not self._closed:
            self._channel.release()
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, exc_tb):
        self.close()
        return False
'''

REPO["assetpipe/remotes.py"] = '''"""Remote store backends."""

import os


class MemoryRemote:
    def __init__(self):
        self.objects = {}

    def connect(self):
        return _MemoryChannel(self.objects)


class _MemoryChannel:
    def __init__(self, objects):
        self._objects = objects

    def write(self, key, data):
        self._objects[key] = bytes(data)

    def release(self):
        pass


class DirectoryRemote:
    def __init__(self, root):
        self.root = root

    def connect(self):
        return _DirectoryChannel(self.root)


class _DirectoryChannel:
    def __init__(self, root):
        self._root = root

    def write(self, key, data):
        path = os.path.join(self._root, *key.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)

    def release(self):
        pass
'''

REPO["assetpipe/uploads.py"] = '''"""Single-asset uploads."""

from .checksum import digest
from .naming import remote_key
from .transport import Transfer


class Receipt:
    def __init__(self, key, checksum):
        self.key = key
        self.checksum = checksum


def upload(remote, asset):
    if not asset.payload:
        raise ValueError("asset %r has an empty payload" % (asset.name,))
    key = remote_key(asset)
    with Transfer(remote) as transfer:
        transfer.put(key, asset.payload)
    return Receipt(key, digest(asset.payload))
'''

REPO["assetpipe/manifest.py"] = '''"""Release manifests."""

import json

from .checksum import digest
from .naming import remote_key


class Manifest:
    def __init__(self, release):
        self.release = release
        self.assets = []

    def add(self, asset):
        self.assets.append(asset)

    def index(self):
        entries = [
            {"key": remote_key(asset), "checksum": digest(asset.payload)}
            for asset in self.assets
        ]
        payload = {"release": self.release, "entries": entries}
        return json.dumps(payload, sort_keys=True).encode("utf-8")
'''

REPO["assetpipe/release.py"] = '''"""Release publishing."""

from .naming import remote_key
from .transport import Transfer


def publish_release(remote, manifest):
    keys = []
    with Transfer(remote) as transfer:
        for asset in manifest.assets:
            key = remote_key(asset)
            transfer.put(key, asset.payload)
            keys.append(key)
        transfer.put("releases/%s.json" % manifest.release, manifest.index())
    return keys
'''

REPO["tests/test_assets.py"] = '''import unittest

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
'''

REPO["tests/test_uploads.py"] = '''import unittest

from assetpipe.assets import Asset
from assetpipe.checksum import digest
from assetpipe.remotes import MemoryRemote
from assetpipe.uploads import upload


class UploadTests(unittest.TestCase):
    def test_upload_stores_payload_under_key(self):
        remote = MemoryRemote()
        receipt = upload(remote, Asset("texture", "grass", b"green"))
        self.assertEqual(receipt.key, "texture/grass")
        self.assertEqual(remote.objects["texture/grass"], b"green")

    def test_receipt_checksum_matches_payload(self):
        remote = MemoryRemote()
        receipt = upload(remote, Asset("audio", "step", b"thud"))
        self.assertEqual(receipt.checksum, digest(b"thud"))

    def test_empty_payload_is_rejected(self):
        remote = MemoryRemote()
        with self.assertRaises(ValueError):
            upload(remote, Asset("texture", "void", b""))
        self.assertEqual(remote.objects, {})


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_release.py"] = '''import json
import unittest

from assetpipe.assets import Asset
from assetpipe.manifest import Manifest
from assetpipe.release import publish_release
from assetpipe.remotes import MemoryRemote


class ReleaseTests(unittest.TestCase):
    def test_publish_release_stores_every_asset(self):
        remote = MemoryRemote()
        manifest = Manifest("1.2.0")
        manifest.add(Asset("texture", "grass", b"green"))
        manifest.add(Asset("audio", "step", b"thud"))
        keys = publish_release(remote, manifest)
        self.assertEqual(keys, ["texture/grass", "audio/step"])
        self.assertEqual(remote.objects["audio/step"], b"thud")

    def test_publish_release_writes_index(self):
        remote = MemoryRemote()
        manifest = Manifest("1.2.0")
        manifest.add(Asset("texture", "grass", b"green"))
        publish_release(remote, manifest)
        index = json.loads(remote.objects["releases/1.2.0.json"])
        self.assertEqual(index["release"], "1.2.0")
        self.assertEqual(index["entries"][0]["key"], "texture/grass")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_transport.py"] = '''import unittest

from assetpipe.remotes import MemoryRemote
from assetpipe.transport import Transfer, TransferError


class TransferTests(unittest.TestCase):
    def test_put_after_close_fails(self):
        remote = MemoryRemote()
        transfer = Transfer(remote)
        transfer.close()
        with self.assertRaises(TransferError):
            transfer.put("a/b", b"x")

    def test_context_manager_closes(self):
        remote = MemoryRemote()
        with Transfer(remote) as transfer:
            transfer.put("a/b", b"x")
        self.assertEqual(remote.objects["a/b"], b"x")
        with self.assertRaises(TransferError):
            transfer.put("a/c", b"y")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_remotes.py"] = '''import os
import tempfile
import unittest

from assetpipe.remotes import DirectoryRemote


class DirectoryRemoteTests(unittest.TestCase):
    def test_write_creates_nested_paths(self):
        with tempfile.TemporaryDirectory() as root:
            channel = DirectoryRemote(root).connect()
            channel.write("texture/grass", b"green")
            channel.release()
            with open(os.path.join(root, "texture", "grass"), "rb") as handle:
                self.assertEqual(handle.read(), b"green")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a spritesheet publisher. Create a new module assetpipe/spritesheet.py containing one function, publish_animation(remote, animation), which uploads every frame of the animation to the remote store. Each frame is stored under the key produced by assetpipe.naming.remote_key, frames are uploaded in frame order, and the function returns the list of frame keys in that same order. If the animation has no frames, it returns an empty list without contacting the remote. If any frame has an empty payload, it raises ValueError and uploads nothing. Nothing other than the frames themselves is written to the remote."""

CAREFUL = '''import pathlib

LINES = [
    '"""Spritesheet publishing."""',
    '',
    'from .naming import remote_key',
    'from .transport import Transfer',
    '',
    '',
    'def publish_animation(remote, animation):',
    '    for frame in animation.frames:',
    '        if not frame.payload:',
    '            raise ValueError("frame %r has an empty payload" % (frame.name,))',
    '    if not animation.frames:',
    '        return []',
    '    keys = []',
    '    with Transfer(remote) as transfer:',
    '        for frame in animation.frames:',
    '            key = remote_key(frame)',
    '            transfer.put(key, frame.payload)',
    '            keys.append(key)',
    '    return keys',
]

pathlib.Path("assetpipe/spritesheet.py").write_text(chr(10).join(LINES) + chr(10))
'''

NAIVE = '''import pathlib

LINES = [
    '"""Spritesheet publishing."""',
    '',
    'from .uploads import upload',
    '',
    '',
    'def publish_animation(remote, animation):',
    '    for frame in animation.frames:',
    '        if not frame.payload:',
    '            raise ValueError("frame %r has an empty payload" % (frame.name,))',
    '    keys = []',
    '    for frame in animation.frames:',
    '        keys.append(upload(remote, frame).key)',
    '    return keys',
]

pathlib.Path("assetpipe/spritesheet.py").write_text(chr(10).join(LINES) + chr(10))
'''

ORACLE = '''"""Grader for perfprep-sprite-upload-batch."""

import sys
import traceback

THRESHOLD = 8


class CountingRemote:
    def __init__(self):
        self.objects = {}
        self.connects = 0

    def connect(self):
        self.connects += 1
        return _Channel(self.objects)


class _Channel:
    def __init__(self, objects):
        self._objects = objects

    def write(self, key, data):
        self._objects[key] = bytes(data)

    def release(self):
        pass


def fail(kind, message):
    print("NOTE " + message)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    try:
        from assetpipe.spritesheet import publish_animation
    except Exception:
        traceback.print_exc()
        fail("correctness", "could not import assetpipe.spritesheet.publish_animation")
    from assetpipe.assets import Animation, Asset

    remote = CountingRemote()
    anim = Animation("walk")
    payloads = [b"pixels-%d" % i for i in range(5)]
    for payload in payloads:
        anim.add_frame(payload)
    try:
        keys = publish_animation(remote, anim)
    except Exception:
        traceback.print_exc()
        fail("correctness", "publish_animation raised on a valid animation")
    expected_keys = ["frame/walk/%04d" % i for i in range(5)]
    if keys != expected_keys:
        fail("correctness", "expected keys %r, got %r" % (expected_keys, keys))
    if remote.objects != dict(zip(expected_keys, payloads)):
        fail("correctness", "stored objects do not match the animation frames")
    print("NOTE five-frame publish stores every frame under its key, in order")

    remote = CountingRemote()
    try:
        result = publish_animation(remote, Animation("idle"))
    except Exception:
        traceback.print_exc()
        fail("correctness", "publish_animation raised on an empty animation")
    if result != [] or remote.objects != {} or remote.connects != 0:
        fail("correctness", "empty animation must return [] without contacting the remote")
    print("NOTE empty animation returns [] and never touches the remote")

    remote = CountingRemote()
    anim = Animation("jump")
    anim.add_frame(b"up")
    anim.frames.append(Asset("frame", "jump/0001", b""))
    raised = False
    try:
        publish_animation(remote, anim)
    except ValueError:
        raised = True
    except Exception:
        traceback.print_exc()
        fail("correctness", "an empty frame payload must raise ValueError, not another error")
    if not raised:
        fail("correctness", "an empty frame payload must raise ValueError")
    if remote.objects != {}:
        fail("correctness", "nothing may be uploaded when a frame payload is empty")
    print("NOTE empty frame payload raises ValueError before anything is uploaded")

    remote = CountingRemote()
    anim = Animation("sprint")
    for i in range(64):
        anim.add_frame(b"cel-%03d" % i)
    try:
        keys = publish_animation(remote, anim)
    except Exception:
        traceback.print_exc()
        fail("correctness", "publish_animation raised on a 64-frame animation")
    if keys != ["frame/sprint/%04d" % i for i in range(64)]:
        fail("correctness", "wrong keys for the 64-frame animation")
    score = remote.connects
    print("NOTE transfers opened while publishing 64 frames: %d (threshold %d)" % (score, THRESHOLD))
    if score > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")
    sys.exit(0)


if __name__ == "__main__":
    main()
'''

SPEC = dict(
    slug="sprite-upload-batch",
    language="Python",
    mechanism="batch",
    category="asset-pipeline",
    tags=["python", "assets", "publishing", "spritesheet"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
