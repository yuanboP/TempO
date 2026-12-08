"""Shared rack fixtures for the tests."""

from patchbay.rack import Jack, Module, Rack


def studio_rack(name="studio", revision=3):
    modules = [
        Module(0, "osc", (
            Jack("OSC Saw", "out", "audio"),
            Jack("OSC Sub", "out", "audio"),
            Jack("OSC FM", "in", "cv"),
            Jack("OSC Sync", "in", "gate"),
        )),
        Module(1, "filter", (
            Jack("VCF In", "in", "audio"),
            Jack("VCF Out", "out", "audio"),
            Jack("VCF Cutoff", "in", "cv"),
        )),
        Module(2, "lfo", (
            Jack("LFO Tri", "out", "cv"),
            Jack("LFO Gate", "out", "gate"),
        )),
        Module(3, "mixer", (
            Jack("Main L", "in", "audio"),
            Jack("Main R", "in", "audio"),
            Jack("Mix Out", "out", "audio"),
        )),
    ]
    return Rack(name, modules, revision=revision)
