"""Shared fixtures for the bench test-suite."""

from assaylab import Descriptor, Sample, default_taxonomy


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


def rack(count):
    """``count`` vials cycling through the eight bench descriptors."""
    out = []
    for i in range(count):
        descriptor = DESCRIPTORS[i % len(DESCRIPTORS)]
        out.append(Sample("S%04d" % i, descriptor, 1.0 + (i % 7)))
    return out


def bench_sheet(count=40):
    from assaylab import SampleSheet

    return SampleSheet(default_taxonomy(), rack(count))
