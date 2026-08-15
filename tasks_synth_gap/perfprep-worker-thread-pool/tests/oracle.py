"""Grader for perfprep-worker-thread-pool."""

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
