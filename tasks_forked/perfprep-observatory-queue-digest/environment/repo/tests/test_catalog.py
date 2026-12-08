from nocturne.catalog import DESCRIPTORS, compile_profile


def test_every_descriptor_compiles():
    for key in DESCRIPTORS:
        profile = compile_profile(key)
        assert profile["key"] == key
        assert profile["bands"]
        assert "exposure" in profile["limits"]
        assert "airmass" in profile["limits"]


def test_band_geometry():
    profile = compile_profile("gemma-4k")
    band = profile["bands"]["U"]
    assert band["width"] == 1000
    assert band["throughput"] == 180
    assert band["neighbours"] == {"B": 200}


def test_neighbours_are_symmetric():
    for key in DESCRIPTORS:
        bands = compile_profile(key)["bands"]
        for name, band in bands.items():
            for other, width in band["neighbours"].items():
                assert bands[other]["neighbours"][name] == width


def test_unknown_instrument():
    try:
        compile_profile("nope")
    except KeyError:
        return
    raise AssertionError("expected KeyError")
