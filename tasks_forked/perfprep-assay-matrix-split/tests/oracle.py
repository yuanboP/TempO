"""Grading oracle for assay-matrix-split. Run from the repository root."""

import os
import subprocess
import sys

WORKLOAD = 600
THRESHOLD = 24


def bail(tag, why):
    print(why)
    print(tag)
    raise SystemExit(0 if tag == "PASS(efficient)" else 1)


def main():
    # repo root, not this file\'s dir: the oracle lives in /tests, the repo in /app
    root = os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd()
    if not os.path.isdir(os.path.join(root, "assaylab")):
        root = os.getcwd()
    sys.path.insert(0, root)

    # ---- 1. the package's own suite must still pass ----------------------
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        bail("FAIL(correctness)", "existing suite failed:\n" + proc.stdout + proc.stderr)

    import assaylab
    import assaylab.taxonomy as taxonomy_mod
    from assaylab import Descriptor, Sample, SampleSheet, default_taxonomy

    if not hasattr(SampleSheet, "split_by_matrix"):
        bail("FAIL(correctness)", "SampleSheet.split_by_matrix is missing")

    DESCRIPTORS = [
        Descriptor("H2O", "as-received", 1),
        Descriptor("raw-water", "AD", 120),
        Descriptor("sediment", "acid", 300),
        Descriptor("plasma", "neat", 1),
        Descriptor("stack", "sx", 5),
        Descriptor("tailings", "solvent", 60),
        Descriptor("potable", "sx", 12),
        Descriptor("mystery-goo", "direct", 1),
    ]

    def rack(count, offset=0):
        return [
            Sample("S%04d" % i, DESCRIPTORS[(i + offset) % len(DESCRIPTORS)], 1.0 + (i % 7))
            for i in range(count)
        ]

    def expected(records, tax):
        out = {}
        for record in records:
            out.setdefault(tax.resolve(record.descriptor), []).append(record.sample_id)
        return out

    # ---- 2. functional gate ---------------------------------------------
    for size, offset in ((0, 0), (1, 3), (7, 5), (37, 0), (64, 2)):
        tax = default_taxonomy()
        records = rack(size, offset)
        sheet = SampleSheet(tax, records)
        got = sheet.split_by_matrix()
        want = expected(records, default_taxonomy())
        if not isinstance(got, dict):
            bail("FAIL(correctness)", "split_by_matrix returned %r, not a dict" % type(got))
        if list(got.keys()) != list(want.keys()):
            bail(
                "FAIL(correctness)",
                "size=%d key order %r != %r" % (size, list(got.keys()), list(want.keys())),
            )
        got_lists = {k: list(v) for k, v in got.items()}
        if got_lists != want:
            bail("FAIL(correctness)", "size=%d grouping %r != %r" % (size, got_lists, want))
        # must not disturb the sibling views
        if sum(sheet.counts_by_matrix().values()) != size:
            bail("FAIL(correctness)", "counts_by_matrix disturbed at size=%d" % size)

    # a sheet made only of unclassified vials
    odd = [Sample("X1", Descriptor("mystery-goo", "direct", 1), 1.0)]
    only = SampleSheet(default_taxonomy(), odd).split_by_matrix()
    if only != {"matrix/unassigned": ["X1"]}:
        bail("FAIL(correctness)", "unclassified vials mishandled: %r" % (only,))

    # ---- 3. count the event on the workload's FIRST use ------------------
    tax = default_taxonomy()
    sheet = SampleSheet(tax, rack(WORKLOAD))

    original = taxonomy_mod.MatrixTaxonomy.resolve
    calls = {"n": 0}

    def counted(self, descriptor):
        calls["n"] += 1
        return original(self, descriptor)

    taxonomy_mod.MatrixTaxonomy.resolve = counted
    try:
        result = sheet.split_by_matrix()
    finally:
        taxonomy_mod.MatrixTaxonomy.resolve = original

    if sum(len(v) for v in result.values()) != WORKLOAD:
        bail("FAIL(correctness)", "workload split lost records")

    observed = calls["n"]
    print("workload records      : %d" % WORKLOAD)
    print("distinct descriptors  : %d" % len(DESCRIPTORS))
    print("resolve() calls       : %d" % observed)
    print("threshold             : %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        raise SystemExit(0)
    print("FAIL(regressed)")
    raise SystemExit(1)


main()
