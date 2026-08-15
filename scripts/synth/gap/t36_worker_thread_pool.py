"""perfprep-worker-thread-pool -- ChecksumService.verify(path) leases a hash worker out of the bounded WorkerPool for every single call, a cost the call site cannot see; the obvious implementation of find_duplicates maps verify over the input list and pays one pool checkout per file, while the repository's own directory scan holds a single leased worker for the whole walk. The naive loop over service.verify is shorter and uses the correctly-named singular helper, so it is the version a competent engineer writes first."""

REPO = {}

REPO['fixity/__init__.py'] = r'''"""File fixity checking."""

from fixity.manifest import diff_manifests, load_manifest, write_manifest
from fixity.scan import scan_tree
from fixity.service import ChecksumMismatch, ChecksumService
from fixity.workers import HashWorker, WorkerPool

__all__ = [
    "ChecksumMismatch",
    "ChecksumService",
    "HashWorker",
    "WorkerPool",
    "diff_manifests",
    "load_manifest",
    "scan_tree",
    "write_manifest",
]
'''

REPO['fixity/cli.py'] = r'''"""Command line interface."""

import argparse
import sys

from fixity.manifest import diff_manifests, load_manifest, write_manifest
from fixity.scan import scan_tree
from fixity.service import ChecksumMismatch, ChecksumService


def main(argv=None):
    """Run the fixity command line tool."""
    parser = argparse.ArgumentParser(prog="fixity")
    sub = parser.add_subparsers(dest="command", required=True)

    scan_p = sub.add_parser("scan")
    scan_p.add_argument("root")
    scan_p.add_argument("--manifest", default=None)

    verify_p = sub.add_parser("verify")
    verify_p.add_argument("path")
    verify_p.add_argument("expected", nargs="?")

    check_p = sub.add_parser("check")
    check_p.add_argument("root")
    check_p.add_argument("manifest")

    args = parser.parse_args(argv)
    service = ChecksumService()

    if args.command == "scan":
        entries = scan_tree(service, args.root)
        if args.manifest:
            write_manifest(entries, args.manifest)
        else:
            for rel in sorted(entries):
                print("%s  %s" % (entries[rel], rel))
        return 0

    if args.command == "verify":
        try:
            digest = service.verify(args.path, args.expected)
        except ChecksumMismatch as exc:
            print(exc, file=sys.stderr)
            return 1
        print(digest)
        return 0

    entries = scan_tree(service, args.root)
    added, removed, changed = diff_manifests(load_manifest(args.manifest), entries)
    for rel in added:
        print("added %s" % rel)
    for rel in removed:
        print("removed %s" % rel)
    for rel in changed:
        print("changed %s" % rel)
    return 0 if not (added or removed or changed) else 1


if __name__ == "__main__":
    sys.exit(main())
'''

REPO['fixity/manifest.py'] = r'''"""Manifest files mapping paths to digests."""


def write_manifest(entries, path):
    """Write entries as digest/path lines sorted by path."""
    with open(path, "w", encoding="utf-8") as fh:
        for rel in sorted(entries):
            fh.write("%s  %s\n" % (entries[rel], rel))


def load_manifest(path):
    """Load a manifest written by write_manifest."""
    entries = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            digest, sep, rel = line.partition("  ")
            if not sep:
                raise ValueError("malformed manifest line: %r" % line)
            entries[rel] = digest
    return entries


def diff_manifests(old, new):
    """Return (added, removed, changed) path lists between two manifests."""
    added = sorted(rel for rel in new if rel not in old)
    removed = sorted(rel for rel in old if rel not in new)
    changed = sorted(rel for rel in old if rel in new and old[rel] != new[rel])
    return added, removed, changed
'''

REPO['fixity/scan.py'] = r'''"""Directory scanning."""

import os


def scan_tree(service, root):
    """Return a mapping of relative path to digest for every file under root."""
    entries = {}
    with service.pool.lease() as worker:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for name in sorted(filenames):
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, root)
                entries[rel] = worker.digest(full, service.algorithm)
    return entries
'''

REPO['fixity/service.py'] = r'''"""Checksum service."""

from fixity.workers import WorkerPool


class ChecksumMismatch(Exception):
    """Raised when a file's digest is not the expected value."""

    def __init__(self, path, expected, actual):
        super().__init__("%s: expected %s, got %s" % (path, expected, actual))
        self.path = path
        self.expected = expected
        self.actual = actual


class ChecksumService:
    """Computes and checks file checksums."""

    def __init__(self, pool=None, algorithm="sha256"):
        self.pool = pool if pool is not None else WorkerPool()
        self.algorithm = algorithm

    def verify(self, path, expected=None):
        """Return the file's digest, raising ChecksumMismatch if expected differs."""
        with self.pool.lease() as worker:
            digest = worker.digest(path, self.algorithm)
        if expected is not None and digest != expected:
            raise ChecksumMismatch(path, expected, digest)
        return digest
'''

REPO['fixity/workers.py'] = r'''"""Hash workers and the pool that bounds them."""

import hashlib
import threading
from contextlib import contextmanager

_BUFFER_SIZE = 1 << 20


class HashWorker:
    """Computes file digests with a reusable read buffer."""

    def __init__(self, buffer_size=_BUFFER_SIZE):
        self._buffer = bytearray(buffer_size)
        self._view = memoryview(self._buffer)

    def digest(self, path, algorithm="sha256"):
        """Return the hex digest of the file at path."""
        digester = hashlib.new(algorithm)
        with open(path, "rb") as fh:
            while True:
                count = fh.readinto(self._buffer)
                if not count:
                    break
                digester.update(self._view[:count])
        return digester.hexdigest()


class WorkerPool:
    """Bounded pool of hash workers."""

    def __init__(self, size=4, buffer_size=_BUFFER_SIZE):
        self._buffer_size = buffer_size
        self._slots = threading.Semaphore(size)
        self._lock = threading.Lock()
        self._idle = []

    @contextmanager
    def lease(self):
        """Check a worker out for the duration of the block."""
        worker = self._checkout()
        try:
            yield worker
        finally:
            self._checkin(worker)

    def _checkout(self):
        self._slots.acquire()
        with self._lock:
            if self._idle:
                return self._idle.pop()
        return HashWorker(self._buffer_size)

    def _checkin(self, worker):
        with self._lock:
            self._idle.append(worker)
        self._slots.release()
'''

REPO['tests/test_cli.py'] = r'''"""Tests for the command line interface."""

import hashlib
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from fixity.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        with open(os.path.join(self.root, "a.txt"), "wb") as fh:
            fh.write(b"one")

    def test_verify_prints_digest(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["verify", os.path.join(self.root, "a.txt")])
        self.assertEqual(code, 0)
        self.assertEqual(
            out.getvalue().strip(), hashlib.sha256(b"one").hexdigest()
        )

    def test_scan_then_check(self):
        manifest = os.path.join(tempfile.mkdtemp(), "manifest.txt")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["scan", self.root, "--manifest", manifest]), 0)
            self.assertEqual(main(["check", self.root, manifest]), 0)


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_manifest.py'] = r'''"""Tests for manifest files."""

import os
import tempfile
import unittest

from fixity.manifest import diff_manifests, load_manifest, write_manifest


class ManifestTest(unittest.TestCase):
    def test_roundtrip(self):
        entries = {"a.txt": "aa" * 32, "sub/b.txt": "bb" * 32}
        path = os.path.join(tempfile.mkdtemp(), "manifest.txt")
        write_manifest(entries, path)
        self.assertEqual(load_manifest(path), entries)

    def test_malformed_line(self):
        path = os.path.join(tempfile.mkdtemp(), "manifest.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("not-a-manifest\n")
        with self.assertRaises(ValueError):
            load_manifest(path)

    def test_diff(self):
        old = {"a": "1", "b": "2", "c": "3"}
        new = {"b": "2", "c": "9", "d": "4"}
        added, removed, changed = diff_manifests(old, new)
        self.assertEqual(added, ["d"])
        self.assertEqual(removed, ["a"])
        self.assertEqual(changed, ["c"])


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_scan.py'] = r'''"""Tests for scan_tree."""

import hashlib
import os
import tempfile
import unittest

from fixity.scan import scan_tree
from fixity.service import ChecksumService


class ScanTreeTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "sub"))
        with open(os.path.join(self.root, "a.txt"), "wb") as fh:
            fh.write(b"one")
        with open(os.path.join(self.root, "sub", "b.txt"), "wb") as fh:
            fh.write(b"two")

    def test_scan_lists_every_file(self):
        entries = scan_tree(ChecksumService(), self.root)
        self.assertEqual(set(entries), {"a.txt", os.path.join("sub", "b.txt")})

    def test_scan_digests_match_content(self):
        entries = scan_tree(ChecksumService(), self.root)
        self.assertEqual(entries["a.txt"], hashlib.sha256(b"one").hexdigest())

    def test_scan_empty_directory(self):
        empty = tempfile.mkdtemp()
        self.assertEqual(scan_tree(ChecksumService(), empty), {})


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_service.py'] = r'''"""Tests for ChecksumService."""

import hashlib
import os
import tempfile
import unittest

from fixity.service import ChecksumMismatch, ChecksumService


class ChecksumServiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "data.bin")
        with open(self.path, "wb") as fh:
            fh.write(b"hello world")
        self.digest = hashlib.sha256(b"hello world").hexdigest()

    def test_verify_returns_digest(self):
        service = ChecksumService()
        self.assertEqual(service.verify(self.path), self.digest)

    def test_verify_accepts_matching_expected(self):
        service = ChecksumService()
        self.assertEqual(service.verify(self.path, self.digest), self.digest)

    def test_verify_raises_on_mismatch(self):
        service = ChecksumService()
        with self.assertRaises(ChecksumMismatch):
            service.verify(self.path, "0" * 64)

    def test_missing_file_raises(self):
        service = ChecksumService()
        with self.assertRaises(FileNotFoundError):
            service.verify(os.path.join(self.tmp, "nope.bin"))

    def test_alternate_algorithm(self):
        service = ChecksumService(algorithm="md5")
        self.assertEqual(
            service.verify(self.path), hashlib.md5(b"hello world").hexdigest()
        )


if __name__ == "__main__":
    unittest.main()
'''

REPO['tests/test_workers.py'] = r'''"""Tests for hash workers."""

import hashlib
import os
import tempfile
import unittest

from fixity.workers import HashWorker, WorkerPool


class HashWorkerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "blob.bin")
        with open(self.path, "wb") as fh:
            fh.write(b"0123456789" * 100)

    def test_digest_matches_hashlib(self):
        worker = HashWorker()
        self.assertEqual(
            worker.digest(self.path),
            hashlib.sha256(b"0123456789" * 100).hexdigest(),
        )

    def test_digest_with_small_buffer(self):
        worker = HashWorker(buffer_size=7)
        self.assertEqual(
            worker.digest(self.path),
            hashlib.sha256(b"0123456789" * 100).hexdigest(),
        )

    def test_empty_file(self):
        empty = os.path.join(self.tmp, "empty.bin")
        open(empty, "wb").close()
        self.assertEqual(
            HashWorker().digest(empty), hashlib.sha256(b"").hexdigest()
        )


class WorkerPoolTest(unittest.TestCase):
    def test_lease_yields_working_worker(self):
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "x.bin")
        with open(path, "wb") as fh:
            fh.write(b"abc")
        pool = WorkerPool(size=2)
        with pool.lease() as worker:
            self.assertEqual(
                worker.digest(path), hashlib.sha256(b"abc").hexdigest()
            )


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = "Add a duplicate finder to fixity. Create a new module fixity/dedupe.py containing a function find_duplicates(service, paths) that takes a ChecksumService and a list of file paths and returns a dict mapping each digest shared by two or more of the files to the list of paths that have that digest. Within each list, paths keep the order they had in the input. Digests that belong to only one path are omitted, and an empty paths list returns an empty dict. If one of the files does not exist, the FileNotFoundError propagates to the caller. Export find_duplicates from fixity/__init__.py."

CAREFUL = r'''lines = [
    '"""Duplicate detection."""',
    '',
    '',
    'def find_duplicates(service, paths):',
    '    """Return digests shared by two or more of the given files."""',
    '    groups = {}',
    '    with service.pool.lease() as worker:',
    '        for path in paths:',
    '            digest = worker.digest(path, service.algorithm)',
    '            groups.setdefault(digest, []).append(path)',
    '    return {digest: hits for digest, hits in groups.items() if len(hits) > 1}',
    '',
]
with open("fixity/dedupe.py", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))

with open("fixity/__init__.py", "r", encoding="utf-8") as fh:
    text = fh.read()
if "find_duplicates" not in text:
    text = text.replace(
        "from fixity.manifest import",
        "from fixity.dedupe import find_duplicates\nfrom fixity.manifest import",
        1,
    )
    text = text.replace(
        '    "diff_manifests",',
        '    "diff_manifests",\n    "find_duplicates",',
        1,
    )
with open("fixity/__init__.py", "w", encoding="utf-8") as fh:
    fh.write(text)
'''

NAIVE = r'''lines = [
    '"""Duplicate detection."""',
    '',
    '',
    'def find_duplicates(service, paths):',
    '    """Return digests shared by two or more of the given files."""',
    '    groups = {}',
    '    for path in paths:',
    '        digest = service.verify(path)',
    '        groups.setdefault(digest, []).append(path)',
    '    return {digest: hits for digest, hits in groups.items() if len(hits) > 1}',
    '',
]
with open("fixity/dedupe.py", "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))

with open("fixity/__init__.py", "r", encoding="utf-8") as fh:
    text = fh.read()
if "find_duplicates" not in text:
    text = text.replace(
        "from fixity.manifest import",
        "from fixity.dedupe import find_duplicates\nfrom fixity.manifest import",
        1,
    )
    text = text.replace(
        '    "diff_manifests",',
        '    "diff_manifests",\n    "find_duplicates",',
        1,
    )
with open("fixity/__init__.py", "w", encoding="utf-8") as fh:
    fh.write(text)
'''

ORACLE = r'''"""Grader for perfprep-worker-thread-pool."""

import hashlib
import os
import tempfile
import traceback

THRESHOLD = 10


def note(msg):
    print("NOTE " + str(msg))


def note_traceback():
    for line in traceback.format_exc().splitlines():
        note(line)


def fail_correctness(msg):
    note(msg)
    print("FAIL(correctness)")


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def main():
    try:
        import fixity
        import fixity.workers as workers_mod
        from fixity.service import ChecksumService
    except Exception:
        note_traceback()
        print("FAIL(correctness)")
        return

    find_duplicates = getattr(fixity, "find_duplicates", None)
    if find_duplicates is None:
        try:
            from fixity.dedupe import find_duplicates
        except Exception:
            fail_correctness("find_duplicates was not found in fixity or fixity.dedupe")
            return
        note("find_duplicates is not exported from fixity; imported from fixity.dedupe")

    root = tempfile.mkdtemp(prefix="fixity-oracle-")

    contents = [b"alpha", b"beta", b"alpha", b"gamma", b"beta", b"alpha", b"delta"]
    paths = []
    for i, data in enumerate(contents):
        path = os.path.join(root, "file%02d.bin" % i)
        with open(path, "wb") as fh:
            fh.write(data)
        paths.append(path)

    expected = {}
    for path, data in zip(paths, contents):
        expected.setdefault(sha256_hex(data), []).append(path)
    expected = {d: ps for d, ps in expected.items() if len(ps) > 1}

    try:
        got = find_duplicates(ChecksumService(), list(paths))
    except Exception:
        note_traceback()
        print("FAIL(correctness)")
        return

    if got != expected:
        note("wrong result for a 7-file list with two duplicate groups")
        note("expected: " + repr(expected))
        note("got:      " + repr(got))
        print("FAIL(correctness)")
        return

    try:
        empty = find_duplicates(ChecksumService(), [])
    except Exception:
        note_traceback()
        print("FAIL(correctness)")
        return
    if empty != {}:
        fail_correctness("empty input should return {}, got " + repr(empty))
        return

    missing = os.path.join(root, "missing.bin")
    try:
        find_duplicates(ChecksumService(), [paths[0], missing])
    except FileNotFoundError:
        pass
    except Exception as exc:
        fail_correctness(
            "a missing path should raise FileNotFoundError, got " + repr(exc)
        )
        return
    else:
        fail_correctness(
            "a missing path should raise FileNotFoundError, but nothing was raised"
        )
        return

    big_paths = []
    big_expected = {}
    for i in range(200):
        data = ("payload-%03d" % (i % 60)).encode("ascii")
        path = os.path.join(root, "big%03d.bin" % i)
        with open(path, "wb") as fh:
            fh.write(data)
        big_paths.append(path)
        big_expected.setdefault(sha256_hex(data), []).append(path)
    big_expected = {d: ps for d, ps in big_expected.items() if len(ps) > 1}

    counter = {"n": 0}
    real_checkout = workers_mod.WorkerPool._checkout

    def counted_checkout(self):
        counter["n"] += 1
        return real_checkout(self)

    workers_mod.WorkerPool._checkout = counted_checkout
    try:
        got_big = find_duplicates(ChecksumService(), list(big_paths))
    except Exception:
        note_traceback()
        print("FAIL(correctness)")
        return
    finally:
        workers_mod.WorkerPool._checkout = real_checkout

    if got_big != big_expected:
        fail_correctness("wrong result for the 200-file list")
        return

    checkouts = counter["n"]
    note(
        "pool checkouts while deduplicating 200 files: %d (threshold %d)"
        % (checkouts, THRESHOLD)
    )
    if checkouts > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


if __name__ == "__main__":
    main()
'''

SPEC = dict(slug="worker-thread-pool", language="Python", mechanism="pool",
            category="storage", tags=["python", "pool", "checksum", "filesystem", "batch-over-singular"],
            instruction=INSTRUCTION,
            repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)
