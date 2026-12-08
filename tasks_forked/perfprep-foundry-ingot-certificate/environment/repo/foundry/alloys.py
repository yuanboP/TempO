"""Composition arithmetic for the heats the yard pours."""


def compositions_for(bench, sample_ids):
    wanted = [sample_id for sample_id in dict.fromkeys(sample_ids) if sample_id]
    if not wanted:
        return {}
    return bench.run_batch(wanted)


def composition_for(bench, sample_id):
    return compositions_for(bench, [sample_id]).get(sample_id)


def dominant_element(composition):
    if not composition:
        return None
    return max(sorted(composition), key=lambda element: composition[element])


def trace_excess(composition, limits):
    over = []
    for element in sorted(composition or {}):
        ceiling = limits.get(element)
        if ceiling is not None and composition[element] > ceiling:
            over.append(element)
    return over


def blend(compositions, weights=None):
    """Average a run of compositions, optionally weighted by tapped mass."""
    rows = list(compositions)
    if not rows:
        return {}
    if weights is None:
        weights = [1.0] * len(rows)
    weights = list(weights)
    if len(weights) != len(rows):
        raise ValueError("one weight per composition, please")
    total = float(sum(weights))
    if total <= 0:
        raise ValueError("tapped mass must be positive")
    mixed = {}
    for composition, weight in zip(rows, weights):
        for element, share in composition.items():
            mixed[element] = mixed.get(element, 0.0) + share * weight
    return {element: value / total for element, value in sorted(mixed.items())}
