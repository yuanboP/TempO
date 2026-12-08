from nocturne.cli import describe, summarise


def test_describe_lists_bands():
    lines = describe("verne-cass")
    assert lines[0].startswith("verne-cass aperture 1500")
    assert any("band R" in line for line in lines)
    assert lines[-1] == "  exposure 45-600s"


def test_summarise_reads_a_queue():
    lines = summarise("obs-1, harrow-2m, V, 300, 150\nobs-2, harrow-2m, B, 300, 150\n")
    assert lines[0] == "settle budget 50s"
    assert lines[1] == "  harrow-2m B,V"
