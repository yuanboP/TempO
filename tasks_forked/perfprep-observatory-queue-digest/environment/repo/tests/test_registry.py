from nocturne.registry import ProfileRegistry, limits_for, profile_for


def test_registry_hands_back_one_profile():
    registry = ProfileRegistry()
    assert registry.profile("gemma-4k") is registry.profile("gemma-4k")


def test_touched_tracks_what_was_asked_for():
    registry = ProfileRegistry()
    registry.profile("harrow-2m")
    registry.bands("gemma-4k")
    assert registry.touched() == ["gemma-4k", "harrow-2m"]


def test_helpers_agree_with_registry():
    registry = ProfileRegistry()
    assert limits_for("harrow-2m") == registry.limits("harrow-2m")
    assert profile_for("verne-cass")["key"] == "verne-cass"


def test_limits_shape():
    assert limits_for("verne-cass")["exposure"] == (45, 600)
