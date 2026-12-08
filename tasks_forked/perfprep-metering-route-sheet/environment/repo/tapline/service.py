"""Counter enquiries -- one customer, one meter, at the desk."""

from . import readings, registry, routes


def counter_lookup(link, meter_id):
    """Answer a walk-in query about a single meter."""
    meter = registry.meter(meter_id)
    return {
        "meter": meter.id,
        "address": meter.address,
        "route": routes.route_for_meter(meter.id),
        "reading": readings.value_for(link, meter.id),
    }


def confirm_ceiling(link, meter_id):
    """Re-read one meter after a customer disputes a ceiling letter."""
    meter = registry.meter(meter_id)
    reading = readings.value_for(link, meter.id)
    if reading is None:
        return "no answer"
    return "over" if reading > meter.ceiling else "under"
