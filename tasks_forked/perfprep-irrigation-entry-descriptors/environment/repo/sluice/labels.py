"""Human readable labels for channel locators."""

from .locator import SERVICE_CLASSES, Locator

TIER_BY_SERVICE = {
    "continuous": "primary",
    "rotational": "secondary",
    "demand": "tail",
}


def channel_path(locator):
    """The channel path as it is written on district maps."""
    return "%s.%s/lat-%d/gate-%d" % (
        locator.district,
        locator.branch,
        locator.lateral,
        locator.gate,
    )


def service_tier(locator):
    """The delivery tier a locator's service class belongs to."""
    return TIER_BY_SERVICE[SERVICE_CLASSES[locator.service_class]]


def describe(locator_text):
    """Descriptor fields for a locator held in its written form."""
    locator = Locator.from_text(locator_text)
    return {
        "channel": channel_path(locator),
        "district": locator.district,
        "tier": service_tier(locator),
    }
