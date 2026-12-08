"""Daily drift check against the certified reference button."""


def drift_against_reference(spectrometer, reference_id, certified):
    """Compare the one certified button on the bench with its paper values."""
    channels = spectrometer.read_one(reference_id)
    return {
        element: round(float(channels.get(element, 0.0)) - float(value), 4)
        for element, value in sorted(certified.items())
    }


def drift_is_acceptable(drift, limit=0.02):
    return all(abs(value) <= limit for value in drift.values())
