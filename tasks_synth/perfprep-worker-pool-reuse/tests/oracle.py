
"""Oracle for perfprep-worker-pool-reuse.

Functional gate: one entry per distinct size, named by name_for, each raster equal
to what resize gives; repeated sizes; the empty list.

Cost gate: pool checkouts, instrumented from outside.
"""

import sys

THRESHOLD = 8


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from imgsvc import DecoderPool, ImageService
    import imgsvc.thumbnails as thumbnails
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(thumbnails, "sheet"):
    emit("FAIL(correctness)", "imgsvc.thumbnails.sheet is not defined")

sheet = thumbnails.sheet

CALLS = {"checkout": 0}
_original_checkout = DecoderPool.checkout


def _counting_checkout(self):
    CALLS["checkout"] += 1
    return _original_checkout(self)


UPLOAD = {"width": 4000, "height": 3000, "seed": 11}
SIZES = [16, 24, 32, 48, 64, 96, 128, 192, 256, 320, 384, 512, 640, 768,
         1024, 1280, 1536, 2048, 16, 64]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
service2 = ImageService(DecoderPool(size=2))
DecoderPool.checkout = _counting_checkout
CALLS["checkout"] = 0
sheet(service2, UPLOAD, SIZES)
observed = CALLS["checkout"]
DecoderPool.checkout = _original_checkout

# ---------------------------------------------------------------- functional gate
service = ImageService()
try:
    got = sheet(service, UPLOAD, SIZES)
except Exception as exc:
    emit("FAIL(correctness)", f"sheet raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "sheet should return a dict")

distinct = []
for size in SIZES:
    if size not in distinct:
        distinct.append(size)
if set(got) != {thumbnails.name_for(size) for size in distinct}:
    emit("FAIL(correctness)", f"expected {len(distinct)} named entries, got {len(got)}")

reference = ImageService()
for size in distinct:
    want = reference.resize(UPLOAD, size)
    have = got[thumbnails.name_for(size)]
    if have != want:
        emit("FAIL(correctness)", f"size {size}: expected {want!r}, got {have!r}")

if sheet(ImageService(), UPLOAD, []) != {}:
    emit("FAIL(correctness)", "an empty size list should give an empty dict")

print(f"NOTE pool checkouts for a sheet of {len(SIZES)} sizes: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
