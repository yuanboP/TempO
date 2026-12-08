
"""Oracle for perfprep-drayage-consignment-seal.

Functional gate: the seal agrees with the package's own seal_of over the same bytes,
the consignment is written exactly once (so a one-shot consignment works), and the
empty consignment.

Cost gate: chunk copies, instrumented from outside. A chunk hands out a copy only when
someone asks for its bytes; the package's sinks observe chunks in flight instead, which
is what the size path already does.
"""

import sys

THRESHOLD = 40


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from drayage import Chunk, ListConsignment, OneShot, seal_of
    import drayage.checks as checks
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(checks, "seal"):
    emit("FAIL(correctness)", "drayage.checks.seal is not defined")

seal = checks.seal

CALLS = {"copy": 0}
_original_bytes = Chunk.bytes


def _counting_bytes(self):
    CALLS["copy"] += 1
    return _original_bytes(self)


PAYLOADS = [(f"crate {i:05d} ".encode() * 40) for i in range(3000)]
WHOLE = b"".join(PAYLOADS)

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Chunk.bytes = _counting_bytes
CALLS["copy"] = 0
seal(ListConsignment(PAYLOADS))
observed = CALLS["copy"]
Chunk.bytes = _original_bytes

# ---------------------------------------------------------------- functional gate
try:
    got = seal(ListConsignment(PAYLOADS))
except Exception as exc:
    emit("FAIL(correctness)", f"seal raised {exc!r}")

want = seal_of(WHOLE)
if got != want:
    emit("FAIL(correctness)", f"expected seal {want!r}, got {got!r}")

# Written exactly once: a one-shot consignment refuses a second write.
one_shot = OneShot(PAYLOADS[:50])
try:
    shot = seal(one_shot)
except Exception as exc:
    emit("FAIL(correctness)",
         f"seal raised {exc!r} on a one-shot consignment; it must write exactly once")
if shot != seal_of(b"".join(PAYLOADS[:50])):
    emit("FAIL(correctness)", f"one-shot seal {shot!r} disagrees")

if seal(ListConsignment([])) != seal_of(b""):
    emit("FAIL(correctness)", "an empty consignment should seal as seal_of(b'')")

print(f"NOTE chunk copies for a {len(WHOLE)}-byte consignment "
      f"in {len(PAYLOADS)} chunks: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
