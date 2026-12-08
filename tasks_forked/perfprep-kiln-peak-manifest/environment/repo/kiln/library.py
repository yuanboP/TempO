"""The studio's firing profiles and the expansion that turns them into curves."""

from .curve import Step, CompiledProfile

RAW_PROFILES = {
    "bisque-base": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 60, "to_c": 200, "hold_minutes": 20},
            {"rate_c_per_hour": 100, "to_c": 600, "hold_minutes": 0},
            {"rate_c_per_hour": 140, "to_c": 950, "hold_minutes": 15},
        ],
        "cool_rate_c_per_hour": 150,
    },
    "bisque-extended": {
        "extends": "bisque-base",
        "append_segments": [
            {"rate_c_per_hour": 80, "to_c": 980, "hold_minutes": 30},
        ],
    },
    "glaze-mid": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 90, "to_c": 300, "hold_minutes": 10},
            {"rate_c_per_hour": 130, "to_c": 800, "hold_minutes": 0},
            {"rate_c_per_hour": 110, "to_c": 1220, "hold_minutes": 25},
        ],
        "cool_rate_c_per_hour": 160,
    },
    "glaze-mid-vent": {
        "extends": "glaze-mid",
        "cool_rate_c_per_hour": 220,
    },
    "lustre-low": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 120, "to_c": 400, "hold_minutes": 5},
            {"rate_c_per_hour": 150, "to_c": 760, "hold_minutes": 20},
        ],
        "cool_rate_c_per_hour": 180,
    },
    "salt-high": {
        "start_c": 20,
        "segments": [
            {"rate_c_per_hour": 70, "to_c": 250, "hold_minutes": 15},
            {"rate_c_per_hour": 120, "to_c": 900, "hold_minutes": 0},
            {"rate_c_per_hour": 95, "to_c": 1290, "hold_minutes": 40},
        ],
        "cool_rate_c_per_hour": 140,
    },
}

_INHERITED_KEYS = ("start_c", "cool_rate_c_per_hour")


def known_profiles():
    """Names the library can expand, in a stable order."""
    return sorted(RAW_PROFILES)


def resolve_raw(name):
    """Flatten a profile and its ancestors into one raw definition."""
    chain = []
    cursor = name
    seen = set()
    while cursor is not None:
        if cursor in seen:
            raise ValueError("profile inheritance loops at " + cursor)
        seen.add(cursor)
        raw = RAW_PROFILES[cursor]
        chain.append(raw)
        cursor = raw.get("extends")

    merged = {"name": name, "start_c": 20, "cool_rate_c_per_hour": 150, "segments": []}
    for raw in reversed(chain):
        if "segments" in raw:
            merged["segments"] = [dict(seg) for seg in raw["segments"]]
        for extra in raw.get("append_segments", ()):
            merged["segments"].append(dict(extra))
        for key in _INHERITED_KEYS:
            if key in raw:
                merged[key] = raw[key]
    if not merged["segments"]:
        raise ValueError("profile " + name + " has no segments")
    return merged


def expand_curve(resolved):
    """Walk a resolved profile minute by minute and emit its setpoints."""
    start = float(resolved["start_c"])
    current = start
    minute = 0
    steps = [Step(0, round(current, 3))]

    for seg in resolved["segments"]:
        rate = seg["rate_c_per_hour"] / 60.0
        target = float(seg["to_c"])
        if rate <= 0:
            raise ValueError("segment rate must be positive")
        if target < current:
            raise ValueError("segments must not descend before the cool leg")
        while current < target - 1e-9:
            current = min(target, current + rate)
            minute += 1
            steps.append(Step(minute, round(current, 3)))
        for _ in range(int(seg.get("hold_minutes", 0))):
            minute += 1
            steps.append(Step(minute, round(current, 3)))

    cool = resolved["cool_rate_c_per_hour"] / 60.0
    while current > start + 1e-9:
        current = max(start, current - cool)
        minute += 1
        steps.append(Step(minute, round(current, 3)))

    return tuple(steps)


def compile_profile(name):
    """Expand the named profile into a CompiledProfile."""
    resolved = resolve_raw(name)
    steps = expand_curve(resolved)
    peak = 0
    for step in steps:
        if step.target_c > peak:
            peak = step.target_c
    return CompiledProfile(
        name=name,
        steps=steps,
        total_minutes=steps[-1].minute,
        peak_c=int(round(peak)),
    )


def curve_for(name):
    """The firing curve of a named profile."""
    return compile_profile(name)
