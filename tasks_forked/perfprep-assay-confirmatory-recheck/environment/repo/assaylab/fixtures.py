"""A small run used by the tests and the demo notebook."""

MATRICES = ("serum", "urine", "saline", "plasma")


def demo_run(count=8):
    """A deterministic run of graded-ready samples."""
    samples = []
    for index in range(count):
        samples.append(
            {
                "sample_id": "D%03d" % (index + 1),
                "matrix": MATRICES[index % len(MATRICES)],
                "readings": {
                    "alt": 45.0 + 7.0 * index,
                    "crp": 18.0 + 11.0 * index,
                    "tsh": 25.0 + 13.0 * index,
                    "k": 32.0 + 4.0 * index,
                },
            }
        )
    return samples
